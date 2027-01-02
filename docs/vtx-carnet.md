# Carnet de VercinToriX

*Carnet vivant de Vercintorix (vtx) : ce qu'est le projet, toutes les solutions et technologies imaginées depuis le
début, ce qui est fait et vérifié, ce qui est resté sur le papier, et les innovations nouvelles ou améliorées.
Refait le 23 octobre 2026, version 0.5 le 24 octobre (vtx 0.5 : le SPU-32 et le SPU-64, vtx64 et vtxc64) ; complété le
15 novembre 2026 (vtx 0.6r : Lugus, la chimie, Belenos, l'ADN vivant, la carte et les promesses), et les fondements y sont
gravés (section 1 bis) ; remis à jour le 26 novembre 2026 (0.845 : Lugus en 128 bits, les cubes nommés, les agents et
leur nemeton, la feuille de route). La première partie est la synthèse ; le journal d'origine (versions 0.1 à 0.4) est gardé tel quel
en annexe ; le journal de l'autonomie (0.5 à SPU-64) est dans `vtx-0-5-autonomie.md`, celui des réactions, de Belenos et
de la 0.6 dans `vtx-reactions.md` (sections 1 à 53).*

> Vercintorix est l'œuvre de son créateur. « Pas touche, ou contactez le créateur, qui sera ravi de poser ses conditions
> pour faire avancer la science. » (`AUTEUR.md`)

---

## 1. Vercintorix en une page

**Vercintorix** (vtx, nom en hommage à Vercingétorix) est un système informatique complet pensé autour d'une idée :
**calculer en couleurs**. La mémoire est le **cube chromatique** (le cube RGB adressé en hexadécimal, `#RRGGBB`),
les nombres sont écrits en **base 4** (le *quit*, deux bits, un chiffre hex valant exactement deux quits), et chaque
valeur se lit aussi comme une **séquence d'ADN** (A C G T, U pour l'ARN). Le projet vise tout, matériel et logiciel :

- **Le matériel rêvé** : un processeur optique, le **SPU** (*spectral processing unit*), où un laser cadence le calcul,
  où la mémoire est une RAM spectrale étagée et le disque une surface d'impression spectrale (section 2).
- **Le logiciel réel** : le langage **vtx** (mots-clés en français, quelques alias gaulois), ses deux compilateurs
  qui produisent toujours les mêmes mots (l'un en Python, l'autre écrit en vtx et qui se compile lui-même), des
  machines qui exécutent le code du SPU (Rust surtout), Ogmios (l'environnement où l'on écrit et lance), et des programmes écrits en vtx :
  jeux, rendu 3D, une IA (le ScoR), la génomique, la compression du cube.

Le matériel n'existe pas : tout tourne en émulation, fidèle au format des mots, des instructions et de la mémoire du
SPU. Le créateur l'a dit lui-même : il n'aura peut-être jamais le matériel ; le logiciel avance quand même.

**Trois piliers sont gravés** (décision du 23 octobre 2026) : le cube chromatique, le quaternaire, l'ADN et l'ARN.
Une nouveauté qui ne respecte pas ces trois lectures n'entre pas. S'y ajoutent, dans le **noyau immuable** du
langage, la **logique à quatre valeurs** de Belnap (inconnu, faux, vrai, variable) et la **partition par
fréquences** (accords, mesures, segments).

**Aujourd'hui (26 novembre 2026, 0.845)**, la machine de vtx est **Lugus** (SPU-128) : **l'entier et le flottant par
défaut ont 128 bits** (depuis le 24 novembre ; ce qui reste en 128 quoi qu'il arrive : `docs/vtx-liste-128.md`). Dunon
(SPU-64) fait le même travail à 64 bits, et `dunon;` fait compter un programme en 64 bits (le graphique) ; Senos (SPU-32)
est gelé. Le programme est une **chimie** (des atomes qui réagissent, des liaisons qui portent les données) ; il se range
en **ADN** qui se vérifie et se répare lui-même, se transcrit en **ARN**, porte sa **carte** (six faces par molécule) et
ses **promesses**. Il se forge en code natif (la forge, par Rust), ou en exécutable par Gobannos (écrit en vtx).
**Belenos** est son moteur graphique, **Taranis** le noyau de la carte graphique, **Ogmios** l'endroit où il s'écrit. Trois agents
l'accompagnent : le **Vergobret** (l'exécution), **Gutuater** (la forge et la garde), le **Druide** (la mémoire des bornes,
les cellules, l'évolution), avec **Ésus** dans la forge ; leur mémoire vit dans le **nemeton** du programme.

---

## 1 bis. Les fondements (gravés le 15 novembre 2026)

*À la demande du créateur : « inscrire le fonctionnement de vtx dans le marbre, dans son innovation et son efficacité ».
Ce qui suit ne change que par une décision du créateur ; le reste du langage s'y conforme. Chaque règle dit pourquoi.*

1. **Les quatre valeurs.** Inconnu 0 (aucune preuve), faux 1, vrai 2, variable 3 (le oui et le non à la fois) : deux bits
   de preuve. Trois valeurs portent une preuve, la quatrième est l'indicateur de son absence. On ne les réduit jamais à
   deux : un logique ne sert pas de condition de `si`, on écrit `selon`, qui traite les quatre cas (le compilateur refuse
   une branche qui ne peut jamais servir). Pourquoi : savoir qu'on ne sait pas, et savoir qu'on est contredit, sont ce
   qu'un programme binaire efface ; mesuré (le duel, le combat) : les mêmes décisions qu'un binaire juste, avec bien
   moins d'instructions.
2. **Le quaternaire dans la machine.** Le quit (deux bits) est l'unité ; un mot de Lugus a 64 quits ; l'entier et le
   flottant par défaut ont la largeur du mot (128 bits, depuis le 24 novembre). **L'étage d'une
   adresse est un quit** (`adr >> 62`) : quatre étages, pas un de plus (l'étage 0 porte le code et la pile, le 1 les
   cubes, le 2 le travail, le 3 le tas, les souvenirs et la provenance). Au-dessus, le langage peut offrir des plans
   virtuels (une table de correspondance) ; le quaternaire reste dans l'adresse de la machine.
3. **Deux compilateurs, les mêmes mots.** Pour chaque machine, la référence en Python et le compilateur écrit en vtx
   (vtx128.py et vtxc128 pour Lugus, vtx64.py et vtxc64 pour Dunon) donnent exactement les mêmes mots ; tout ajout se fait
   dans les deux. Pourquoi : deux compilateurs écrits différemment qui s'accordent au mot près, c'est une preuve.
4. **Le chemin et les brins.** Un programme **naît en ARN** (U, le travail : `lugus arnc`) et **se fixe en ADN** (T, le
   gardé : `lugus retrotranscrire`). Les stations, vtx → ARNc ⇄ ADN ⇄ hex ⇄ cube, rendent les mêmes mots dans les deux
   sens. Le chemin est fait en vtx, par le lecteur d'ADN (`chimie/adn.vtx`).
5. **Les témoins : aucune erreur muette.** La signature de chaque molécule, l'ombre (Reed-Solomon sur des colonnes
   entrelacées) et les neutrons (quaternaires, sur GF(4)) se recoupent ; une réparation n'est gardée que si deux témoins
   l'appuient (la triangulation) ; au-delà, la molécule est gardée telle quelle, pour la preuve. Le texte gardé et la
   signature du compilateur donnent la rétrotranscription : vrai, faux (retouché), inconnu (le compilateur a changé).
6. **La carte : six faces et un centre**, comme un dé, en trois paires opposées : ce qu'elle est et ce qu'elle touche
   (rien, lit la mémoire, écrit la mémoire, le monde) ; ses racines (qui l'appelle) et ses branches (ce qu'elle appelle) ;
   ses promesses et sa mémoire (l'empreinte de son texte, son histoire d'un rangement à l'autre). Le centre est son état
   de Belnap **à chaque lecture**.
7. **Les promesses : la carte constate, la promesse engage.** `touche rien | lecture | memoire | monde`, `exige`,
   `garantit`, `exemple`, les unités physiques, `lourd` : le programmeur promet, la machine vérifie, une promesse rompue
   arrête la compilation et le rangement avec ce qui la rompt. Pourquoi : ce qui est promis et vérifié, une IA ou un
   humain peut s'y fier sans relire le code ; c'est ce qui rend vtx natif pour l'IA.
8. **Le doute ne se comble pas.** Ce qui n'est pas su est dit inconnu, jamais deviné ; quand il faut choisir sans savoir,
   le doute va du côté prudent. La grammaire n'a pas d'ambiguïté (un texte ne se lit que d'une façon) : l'ambiguïté vit
   dans le sens (les quatre valeurs, et les lectures : `supposons … parmi … retenir`, 0.6s).
9. **Le crible.** Chaque ajout vient avec son essai chiffré ; ce qui ne sert pas se retire (trois couches qui servent,
   plutôt que vingt) ; la vitesse ne passe jamais avant le fonctionnement natif (le chemin, l'épissage, les atomes et les
   molécules, Belenos), et les écarts avec C et Rust sont dits tels qu'ils sont mesurés.
10. **Comment on ajoute** : les deux compilateurs (et le lecteur en vtx s'il est touché) ; la référence en Python quand il
    y en a une, octet pour octet ; un test joué par `verifier.py` ; la documentation ; un essai sur le PC du créateur par
    un `.bat`.

---

## 2. Le matériel imaginé : le SPU spectral

*Rien de cette section n'est construit ; c'est le but lointain, décrit par la spécification (`specification-spu`,
v0.5). Le logiciel lui reste fidèle par les formats.*

| Élément | Idée | Statut |
|---|---|---|
| **Horloge laser** | un laser cadence le signal, comme une horloge ; il n'est pas continu | idée |
| **MAR à 8 lasers** | le registre d'adresse mémoire est la seule source de lumière ; ses voies sont associées à des plages hex | retenu (idée) |
| **Prisme** | sépare la lumière vers la RAM côté CPU et la RAM côté GPU, chacun sa part de l'espace des couleurs | retenu (idée) |
| **SPRAM** | RAM spectrale étagée : 4 étages (0 CPU, 1 GPU, 2 partagée, 3 disque), une notation d'étage qui aiguille les données | retenu ; dans le logiciel |
| **Disque spectral** | surface d'impression spectrale (« un million de couleurs ») écrite par les lasers du MAR | idée |
| **Chipset** | seul traducteur : regroupe les quits en binaire/hex pour PCIe et USB ; tout le reste vit en optique | retenu |
| **Cache RGBA** | des LED RGBA maintenues à la couleur commandée (comme une WS2812) : la valeur reste lisible à tout instant | proposé (banc d'essai possible) |
| **Version 1 / version 2** | hybride (la lumière transporte et calcule l'algèbre linéaire, l'électronique décide), puis tout-optique à flux (des lignes à retard comme tampons, un programme = des routes) | feuille de route |
| **Tranches à 4 coins** | une région du cube décrite par 4 points, les points internes par interpolation (un produit scalaire sur 4 voies : naturel en optique) | proposé |
| **Code de Morton** | entrelacer les quits des trois axes pour que deux points proches aient des adresses proches | proposé |

**Mesure du canal** (simulation `canal_spectral.py`) : 1 quit par voie (4 niveaux) demande 26 dB de rapport
signal/bruit (avec correction d'erreur), 2 quits (16 niveaux) 40 dB, 4 quits (256 niveaux) 65 dB. D'où le choix
par défaut d'un quit par voie dans les liaisons, et 256 niveaux seulement aux frontières. Au-delà de 16 niveaux,
l'étalonnage de la diaphonie entre couleurs (matrice 3×3) est obligatoire.

**Canal caché T/U** : T et U valent tous deux 3 ; le choix entre eux peut porter un bit caché sur les quits à 3,
soit +12,5 % de capacité (au plus +16 % en déformant la statistique, ce qui le rend détectable). Étudié, **non
retenu en matériel** (une position à 5 symboles casserait l'arithmétique modulo 4) ; possible en logiciel, à la
frontière de sérialisation.

---

## 3. Les trois piliers et le noyau

### 3.1 Le cube chromatique

- **Un point** s'écrit `#RRGGBB` : 24 bits, 12 quits, 16 777 216 points ; x = RR, y = GG, z = BB.
- **Le mot du SPU-32** est `#RRGGBBAA` (32 bits, 16 quits, 4 voies R V B A).
- **Le mot du SPU-64**, le **point profond**, est `#RRRRGGGGBBBBAAAA` (64 bits, 32 quits, 16 bits par voie, couleur
  profonde HDR). Un `#RRGGBB` écrit dans un programme 64 bits « s'approfondit » : chaque octet c devient c × 257.
- **Un étage** est un cube de 256³ mots ; il y a 4 étages.
- **L'adresse longue** (SPU-64) : étage (bits 63-62), **fréquence** du cube (bits 47-24), `#RRGGBB` (bits 23-0). Un
  étage contient ainsi 16 millions de cubes de 16 millions de mots ; un pointeur porte son cube.
- **Les cubes s'additionnent par fréquences** : idée du créateur, d'abord comme un adressage sur des canaux de
  longueur d'onde (`accorder` sur le SPU-32), puis comme champ de l'adresse longue.
- **Cubes sur disque** (`ranger_cube`) : fichiers `cube64-ÉTAGE-FRÉQUENCE.cub`, relus **page par page au premier
  accès**, pour qu'un très gros modèle se parcoure sans être chargé entier.
- **Le cube de transfert jetable** : un cube sert de brouillon et `jeter_cube` le vide d'un coup (ses pages quittent
  la mémoire). Premier vrai usage : les variables de la fonction en cours dans vtxc64 (section 8.6).
- **L'ombre du cube** : sa projection 2D, là où le binaire trouve sa place (une ombre est une surface). Faite en
  bit par voxel (`ombre/`) et en quit par voxel (`feu/`).
- **La texture volumique** : un étage = 256³ couleurs, un volume entier ; quatre étages pour quatre attributs PBR
  (idée, et base de Gobatix).

### 3.2 Le quaternaire

- **Le quit** : 2 bits, un chiffre en base 4. Un chiffre hex = 2 quits, exactement : le hex n'est pas une base
  concurrente, c'est le groupement du quaternaire.
- **Les entiers sont quaternaires par nature** : un mot de 32, 64 ou 128 bits est exactement 16, 32 ou 64 chiffres en
  base 4, et l'addition binaire est l'addition en base 4 chiffre par chiffre. Le langage le montre (`0q…`, `<<q`,
  `>>q`, `.q(i)`).
- **Opérations quit par quit en instructions** : MIN4, MAX4, ADDM4, CMP3, QEGAL (égalité de chaque quit), COMPTE
  (bits à 1), LDQ et STQ (un quit d'un tableau rangé), EXQ (un quit d'un registre), ET4, OU4, NON4, ANTI (Belnap
  sur tous les quits d'un mot).
- **Les flottants quaternaires** (le cœur nouveau du SPU-64) : un quit d'**état de Belnap** (inconnu, négatif,
  positif, variable), un exposant **en base 4**, une mantisse en quits dont le premier n'est pas nul.

| Format | Taille | Exposant | Mantisse | Précision | Étendue |
|---|---|---|---|---|---|
| `flottant_32` | 32 bits | 8 bits (biais 138) | 11 quits | 21 à 22 bits | ≈ 10^±76 |
| `flottant` (64) | 64 bits | 10 bits (biais 537) | 26 quits | 51 à 52 bits | ≈ 10^±308 |
| `flottant_petuar` | 128 bits | 14 bits (biais 8 247) | 56 quits | 111 à 112 bits | ≈ 10^±4931 |

  Valeur : mantisse × 4^(max(E, 1) − biais). **Ce que le quaternaire apporte** : une mémoire nulle vaut *inconnu*,
  une contradiction (0/0, ∞ − ∞, racine d'un négatif) vaut *variable* ; l'IEEE confond les deux dans un NaN. **Le prix
  honnête** : sans bit caché en base 4, un ou deux bits de précision de moins que l'IEEE. L'IEEE reste pour l'échange
  (`vers_ieee64`, `de_ieee64`, `vers_ieee128`…).

### 3.3 La logique à quatre valeurs (Belnap)

- **Origine** : idée du créateur (vrai, faux, variable, et l'antimatière ; un essai précédent en Rust « avait tourné
  à l'enfer »). Forme retenue : la logique de **Belnap (1977)**, deux bits de preuve par valeur (v, f), rangés dans un
  quit : **inconnu 0** (aucune preuve), **faux 1**, **vrai 2**, **variable 3** (preuves dans les deux sens : le bruit,
  la contradiction).
- **L'antimatière** devient l'opération `anti`, qui échange inconnu et variable : le cube et l'**anti-cube**
  échangent les triangles rouge-vert-bleu et cyan-magenta-jaune.
- Toutes les opérations sont des ET, OU et échanges de bits : la même instruction traite un logique ou tous les
  logiques d'un mot (16 sur le SPU-32, 32 sur le SPU-64). `et4`, `ou4`, `non4`, `anti`, `fusion`, `consensus`,
  `selon` (qui oblige à traiter les quatre cas).
- **Un logique ne sert jamais de condition** : il faut `selon`, ou une comparaison (`x == vrai`).
- **La frontière binaire** : `binaire()` et `quaternaire()` passent au code d'échange 0 non, 1 oui, 2 inconnu,
  3 variable ; le cœur reste Belnap.
- Usages vérifiés : capteurs bruités, analyse d'initialisation des variables (vrai sur tous les chemins, faux sur
  aucun, variable sur certains : le bogue caché, inconnu : code mort), dictionnaire à états (`affirmer`, `nier`,
  `savoir`), correction d'erreur diamant, ScoR.

### 3.4 L'ADN et l'ARN

- **L'alphabet** : A = 0, C = 1, G = 2, T = U = 3 ; la première lettre est la plus forte. `adn"ACGT"` écrit un nombre
  (32 bases dans un entier de 64 bits, 64 dans un entier de 128).
- **T (ADN) est le résultat fixé, U (ARN) est le travail** (décision du 23 octobre).
- **Le brin de chaque mot** (SPU-64) : un quit de marque à côté de chaque mot (1/32 de mémoire en plus) : libre, ADN,
  ARN. **Une écriture dans un mot ADN arrête la machine** : le code, les textes et les données d'un programme sont
  ADN dès le départ, une protection native. `fixer(x)` (ARN → ADN), `copier_arn(x)` (une copie de travail),
  `est_fixe`, `est_arn`, `brin(adresse)`, `marquer_adn`, `marquer_arn`, `liberer_brin` (instruction MARQUE).
- **Transcription et rétrotranscription** : copier l'ADN en ARN pour travailler, refixer l'ARN en ADN pour garder.
- **Les hypothèses** (`hypothèse { … annuler; … valider; }`) : les écritures d'un bloc sont journalisées ; annuler les
  défait. C'est la place naturelle de U.
- **Le double brin** (jeu des ennemis) : l'ADN porte l'état validé, l'ARN le déplacement hypothétique ; le résultat ne
  dépend plus de l'ordre des mises à jour (0 % de scénarios dépendants contre 48,5 % sur place).
- **L'épissage** : le compilateur retire les « introns » (les instructions qui ne font que déplacer une valeur),
  comme un ARN messager mûrit (section 8.4).
- **La compression ADN/ARN du cube** : la forme comprimée est l'ADN (passive), un bloc transcrit en clair est l'ARN ;
  on peut aussi lire un voxel directement dans l'ADN, ce que zip ne permet pas.
- **La complémentarité** (idée, 23 octobre) : avec A, C, G, T codés 0 à 3, les paires A–T et C–G donnent 3 − q, c'est
  le complément bit à bit du mot (`~x`, une instruction) ; le brin anti-sens des biologistes, c'est `~x` puis les quits
  lus à l'envers. En Belnap, le complément échange inconnu et variable, vrai et faux.
- **La signature de l'auteur** (idée) : le choix T ou U sur les quits à 3 d'un cube fixé porte un filigrane, sans
  changer aucune valeur. Honnêtement : un filigrane, pas une protection forte (une vraie signature passe par une clé).

### 3.5 La musique et les fréquences : la partition des tâches

- **L'idée du créateur** : une note = une fréquence signature = une tâche ; un accord = des tâches en parallèle ; la
  mélodie = l'ordre ; la mesure = une barrière de synchronisation ; le silence = une attente. Une partition est un
  diagramme de Gantt.
- **Fait** : toute suite d'au moins deux appels de fonctions devient un **accord** ; le compilateur calcule ce que
  chaque appel lit et écrit (zones, entrées et sorties, appels compris) et range les tâches sans conflit dans une
  même **mesure**. Chaque fonction reçoit une note (la4 = 440 Hz, canal optique 193,70 THz). Rien à écrire dans le
  programme.
- **Les boucles en segments** (`pour i dans 0..N en segments { … }`) : la boucle se découpe en tâches, avec preuve
  d'indépendance ; **les tableaux cumulés** (`cumulant histo`) : une copie par segment, additionnées à la fin.
- **Le moteur V6** (image du créateur) : 6 **cylindres**, 6, 12 ou 18 segments (3 temps par piston) ; `en segments`
  vaut 12. Les segments portent les **ordinaux gaulois** de La Graufesenque : *cintux, allos, tritios, petuarios,
  pinpetos, suexos…* (`flou·tritios`).
- **Le multicœur réel** : la machine Rust joue les tâches d'une mesure sur de vrais cœurs (par défaut les cœurs moins
  un, laissé au système). Mesuré : ombre 256³, ×1,65 sur 2 cœurs ; ×18 en tout avec le code natif.
- **Une erreur reconnue** : l'ancien calcul donnait des canaux propres à chaque accord imbriqué ; refait avec des
  cylindres partagés (les gains « ×6 sur 6 cylindres » étaient faux : ×4,7).

---

## 4. Le langage vtx

### 4.1 Ce qu'on écrit

```
constante N = 64;
structure Point { x, y }
tableau genome[16384] de quits @2[0];

fonction principal() {
    soit p = Point { x: 3, y: 4 };
    soit c = #FF8000;                       // une couleur : un point du cube
    soit a = adn"GATTACA";                  // un nombre écrit en bases
    soit x = 1.5;                           // flottant quaternaire de 64 bits
    selon et4(vrai, inconnu) { vrai { afficher("oui"); } faux, inconnu { afficher("pas sûr"); } autre { } }
    pour i dans 0..N en segments { @2[100 + i] = i * 3; }
    hypothèse { @3[200] = 7; si x < 1.0 { annuler; } }
    afficher(p.x + p.y, c.r, a, x);
}
```

- **Mots-clés en français** : `fonction soit si sinon tantque retour constante pour dans donnees arrêter continuer
  hypothèse annuler valider selon` ; alias `et`, `ou`, `non`, `entree`, `données`, `arreter`.
- **Types** (Lugus) : `entier` (128 bits), `entier_32` (`5S`), `flottant` (quaternaire, 128 bits), `flottant_64`
  (`1.5D`), `flottant_32` (`1.5S`), `logique`, `texte`, `point` (le point de matière), structures et références,
  tableaux (fixes, dynamiques `[a, b]`, de quits, de logiques, de flottants), dictionnaires ; les cubes nommés (`cube
  relief @2;`, 0.845). La référence : `docs/vtx-langage.md`.
- **Le cube dans le langage** : `@e[a]` (étage e), `@(x)[a]` (étage calculé), `@[a]` (adresse longue), champs
  `.r .v .b .a` (16 bits sur le SPU-64), `.q(i)`, `cube_adresse`, `ranger_cube`, `jeter_cube`, `gdot`, `gemv`.
- **Signés** par des opérateurs pointés : `.< .<= .> .>= ./ .% .>>`.
- **Prélude** (écrit en vtx, compilé seulement s'il sert) : textes, listes, dictionnaires à hachage, mathématiques
  (fdlibm porté en flottant quaternaire, à moins de 2 ulps), hasard reproductible et `bruit()` de la machine,
  affichage le plus court qui redonne le nombre (Dragon4 exact), dessin (`pixel`, `trait`, `triangle`…), mémoire
  (`liberer`, `ramasser`, `sauver_tas`), voix (`parler`).

### 4.2 Les versions

| Version | Date | Ce qu'elle a apporté |
|---|---|---|
| 0.1 | mi-octobre 2026 | le langage de base, `vtx.py` (compilateur, assembleur, émulateur), premiers programmes (mémoire associative, spectres, canal T/U, chariot) |
| 0.2 | | étage variable, `&& || !`, `pour`, `constante`, `donnees`, prélude, `gemv`, priorité comme en Rust, division par zéro définie, élagage et sauts directs |
| 0.2.2 | | `arrêter`, `continuer`, alias, étages nommés (CPU, GPU, PARTAGE, DISQUE), corpus de conformité, machines Java et JavaScript |
| 0.3 | | données en segment, signés, tableaux et structures, `importer`, hypothèses, débogueur par instruction |
| 0.4 | 20 octobre | flottants binary32, longs, débogueur au niveau du source, partition des tâches, segments, cumulants, V6, logique de Belnap, QEGAL et COMPTE, tableaux de quits, réécriture en 16 éléments d'un coup |
| 0.5 (autonomie, paquet `vtx-0.5` le 24 octobre) | 20-24 octobre | texte, tas, références, canaux de fichiers ; **vtxc se compile lui-même** ; `vtx.exe` sans Python ; code natif ; atelier ; tableaux dynamiques, dictionnaires, ScoR ; ramasse-miettes ; flottants de 64 bits, entiers de 128 bits, `flottant_petuar` ; variables en registres, épissage, LDQ/STQ, Belnap en instructions ; **SPU-64**, vtx64.py et vtxc64 (point fixe, embarqué dans `vtx64.exe`), atelier sur la SPU-64, tables dans les cubes, expansion en ligne, règle échange |
| SPU-64 | 23 octobre | la machine 64 bits (point profond, adresse longue, brin, flottants quaternaires) ; `vtx64.py` ; **vtxc64 se compile lui-même** sur le SPU-64 |
| Lugus (0.5, suite) | 25 octobre – 10 novembre | le SPU-128 (point de matière, deux instructions par mot), vtx128.py et **vtxc128** (point fixe), la forge de Lugus ; les réactions (atomes, liaisons, vagues, contrats, unités, exemples, souvenirs, provenance) ; l'ADN fiable (trois témoins) et vivant (isoformes, épigénome, patrouille) ; **Belenos** (le fluide, le tableau de l'Auvergne, les cylindres) et **Taranis** (SPIR-V) ; les .exe Windows sans Rust ; Lugus traduit en x86-64 |
| 0.6 | 10 – 15 novembre | les flottants traduits, les quatre valeurs aux bords du monde, `logique[]`, Dunon au niveau de Lugus ; le codon et le gène, `selon` sur plusieurs lectures ; la vitesse (2,9 à 4 fois le C) ; le chemin de l'ADN tout en vtx, dans les deux sens, l'ARNc ; la carte à six faces et son centre ; les promesses `touche` |
| 0.61 | 17 novembre | le vocabulaire étendu : 202 mots (Rust, ses extensions, Arduino, UE5, Blender), en français, par familles, sur Lugus et Dunon ; un mot pour tous les types, sans table ; Dunon reçoit le vocabulaire des nombres |
| 0.61b | 17 novembre | les modules promis par leur empreinte (`importer … empreinte`) ; `reste` exact sur les flottants, aux trois largeurs, sur Lugus et Dunon |
| 0.62 – 0.69 | 17 – 21 novembre | le catalogue des modules et son cube ; les cubes mères ; les faces dans le cube ; simplifier (ADN, ARNc, cube) ; le glossaire ; l'épreuve d'Alésia ; t[i] vérifié par la machine (LDT, STT) ; Ogmios indépendant, la paillasse en grille |
| 0.71 – 0.818 | 22 – 23 novembre | Belenos : le val, le paysage dans le cube, la lumière en calques, le vergobret (la carte des pages, l'équipe de cœurs, la mesure), Divona, la carte graphique par la forge |
| 0.819 – 0.832 | 24 novembre | la partie graphique refaite : l'épreuve de Gergovie (C++, vtx, Taranis), Taranis le noyau de la carte, les étages, le lot ; Gutuater (la synapse quaternaire, les gènes lot, fondre, la carte directe) |
| 0.833 – 0.843 | 24 – 25 novembre | **Lugus en 128 bits** (l'entier par défaut), `dunon;`, −1 sur tout le mot ; Ésus (les codons de 64 bits prouvés) et le Druide (la mémoire des bornes, le codon, les cellules, l'évolution) ; le monde d'un seul tenant ; la liste de sécurité du 128 |
| 0.844 – 0.845 | 26 novembre | l'ombre revenue au calcul exact (les approximations dans la branche `ombre-approchee`) ; **les cubes nommés** ; le lieu des gènes par empreinte ; le nemeton ; les documents remis à jour |

---

## 5. Les compilateurs

| Compilateur | Écrit en | Cible | Rôle |
|---|---|---|---|
| `vtx.py` | Python | SPU-32 | la référence historique |
| `vtxc` (`vtxc.vtx`) | vtx | SPU-32 | se compile lui-même (point fixe), embarqué dans `vtx.exe` |
| `vtx64.py` | Python | SPU-64 | la référence 64 bits |
| `vtxc64` (`vtxc64.vtx`, 8 000 lignes) | vtx | SPU-64 | se compile lui-même sur le SPU-64 (point fixe M0 = M1 = M2) |
| `vtx128.py` | Python | Lugus (SPU-128) | la référence de Lugus, la machine de vtx |
| `vtxc128` (`vtxc128.vtx`, plus de 13 000 lignes) | vtx | Lugus | se compile lui-même (point fixe, 182 681 mots) ; embarqué dans `lugus`, Ogmios et les .exe |

**La règle d'or** : les deux compilateurs d'une même machine produisent **exactement les mêmes mots**, vérifié sur
des milliers de programmes aléatoires, la suite de tests, les programmes du paquet et le compilateur lui-même.
Toute évolution se fait dans les deux.

**Le point fixe** (la preuve de l'autonomie) : le compilateur écrit en vtx est compilé une fois par Python (M0) ; M0
le compile (M1), M1 le recompile (M2) ; M1 = M2 mot pour mot. `vtx renouveler` fait passer une amélioration du
compilateur sans Python.

---

## 6. Les machines et l'outillage

- **Machines du SPU-32** : Python (référence), Java (retirée à la demande du créateur), JavaScript interprété et
  traduit en fonctions (×3,4), **Rust** (`vtx-spu`, `vtx`, `ogmios`), et la **traduction en code natif** par rustc
  (×12 ; mise de côté : on n'y touche plus). Un **corpus de conformité** (487 programmes) : toutes les machines
  donnent les mêmes sorties, le même nombre d'instructions et la même mémoire.
- **Machines du SPU-64** : Python (`spu64/`, flottants par fractions exactes) et Rust (`vtx64`, 150 à 190 millions
  d'instructions par seconde, un cache séparé pour la page du code) ; corpus de 503 programmes ; plus de 40 000
  programmes aléatoires identiques. `vtx64 profil` compte les instructions par adresse.
- **`vtx.exe`** : la machine Rust qui embarque vtxc déjà compilé : `vtx programme.vtx` compile et exécute sans Python.
- **Ogmios** : en console (séquences ANSI, sans bibliothèque) puis en fenêtre Win32 écrite directement (éditeur,
  menus, cube en perspective / à plat / en quits, terminal, onglets Sortie et Terminal, arbre des liaisons du tas, pas
  à pas F7 F8 F9 F5, vue quaternaire et Belnap des registres). `vtx installer` associe les fichiers `.vtx` (icône du
  cube écrite par la machine elle-même). Depuis le 23 octobre, Ogmios travaille **par défaut sur la SPU-64**
  (vtxc64 embarqué ; registres de 64 bits, points profonds vus en 32 bits dans le cube, `cube ÉTAGE FRÉQUENCE`,
  vraie valeur au clic ; Ctrl+M repasse sur la SPU-32).
- **`vtx64.exe`** : la machine du SPU-64 avec vtxc64 embarqué : `vtx64 programme.vtx` sans Python, `vtx64 renouveler`
  avec point fixe exigé.
- **Le débogueur au niveau du source** : directives `.ligne`, `.fonction`, `.var` mises de côté par l'assembleur (code
  identique à l'octet), points d'arrêt par fichier et par ligne, pile, valeurs typées.
- **Gobatix** (même programme que Coatvtx, nom d'un dieu gaulois) : le futur modeleur, peinture et animation. Premier
  pas : service graphique, cube qui tourne, cube chromatique dessiné. Décidé : un cube vide comme zone de
  modélisation, de texture et de peinture, repérée en xyz hexadécimal ; la case contient un point profond (couleur,
  et l'état de Belnap dans l'alpha : inconnu = vide, vrai = matière, faux = creusé, variable = conflit).
  Deuxième pas (24 octobre, 0.5) : **l'interactif**, sur les deux machines (services 16 à 21) : `souris()`,
  `touche()`, `appuyee()`, `molette()`, `horloge()`, `cadence()` ; l'image finie (double tampon) ; Ogmios montre
  l'animation pendant qu'elle tourne, lui donne la souris et le clavier, l'enregistre en **GIF** (Ctrl+G) ;
  `vtx gobatix64`. **L'anti-cube exploité** : `anti_couleur` (255 − c, involutive) pose curseurs et objets animés sans
  sauvegarder le fond ; le GIF n'écrit que la différence d'une image à l'autre, les points inchangés étant *inconnus*
  (transparents). Les scénarios de gestes (`--scenario`) rejouent un programme interactif sans écran :
  `tests/test_gobatix.py`, même GIF octet pour octet sur le SPU-32 et le SPU-64.
- **Lugus** (SPU-128, la machine de vtx depuis le 25 octobre) : la machine Rust (`lugus`, `spu128.rs`) et sa référence en
  Python ; les cubes en pages (seize cases, l'annuaire, la table : l'ombre « en nuances », section 6 bis) ; les services
  (fichiers, octets, voix, toile, machine fille, compteur d'instructions). **La traduction en x86-64** (`natif128.rs`) :
  au lancement d'un .exe de Lugus, ses mots deviennent des instructions du processeur (les opérations de 64 et 128 bits,
  les flottants quaternaires, la mémoire sans appel quand la page est en cache, les drapeaux morts sautés) ; le même
  texte et le même compte d'instructions que Lugus seul. Mesuré (le banc de la section 39 de `vtx-reactions.md`) : 2,9
  fois le temps du C à 128 bits, 4,0 fois à 64 bits ; 9 fois plus rapide que Java à 128 bits.
- **Les .exe de Lugus** (`vtx exe128`, Ctrl+E dans Ogmios) : la machine, le programme compilé et ses fichiers dans un
  seul exécutable Windows ; une vitrine (fenêtre) quand il est lancé d'un double clic. Ni Rust ni Python chez
  l'utilisateur. Senos a aussi son .exe, écrit directement en x86-64 par `natif.py` (PE32+, KERNEL32 seul).
- **Ogmios** (Ogmios, `ogmios.exe`) : le texte, **la paillasse au centre** (les atomes d'une réaction en cases, les
  liaisons en courbes, dans les deux sens avec le texte ; la carte du programme), le cube, la visionneuse (images, sons,
  exécutables), le débogueur par les noms ; F5 sur Lugus compile, range l'ADN avec sa carte, puis lance ; la fenêtre des
  explications montre les six faces et le centre de la fonction choisie.
- **Le miroir et l'opposé** (24 octobre) : idée du créateur, un RAID à double cube en miroir et un retour
  d'information simultané. Le miroir et l'opposé réunis donnent le double rail, c'est-à-dire Belnap bit par bit.
  Réalisé : **les cubes sur disque en miroir inversé** (le cube et son anti-cube, `etat_disque()`, réparation d'une
  copie perdue) ; **le cube des noms** dans vtxc64 (chaque nom haché une fois, sa place est son identité, les tables des
  rôles en miroir : −8,7 % sur la compilation de vtxc64) ; **les appels en série** `f(a): x, y, z;` (écrire moins).
  **L'ombre, troisième voix** (idée du créateur, « l'ombre en binaire, comparée sur les colonnes de liaison du cube,
  avec une formule intégrant le hex ») : par colonne de 256 mots, neuf ou exclusifs, dont huit suivent les bits de la
  coordonnée BB ; un mot abîmé est retrouvé, situé et rectifié ; les contradictions entre le cube et son anti-cube sont
  tranchées. 3,5 % du cube.
  **L'abîme en mode commun résolu** : l'anti-cube est rangé par symétrie centrale (le mot #RRGGBB à
  #(FF-RR)(FF-GG)(FF-BB), valeurs complémentées) ; la même place des deux fichiers porte deux mots différents, donc le
  même bit inversé ou la même page effacée dans les deux devient deux erreurs distinctes, rectifiées par l'ombre.

---

## 6 bis. Belenos : le moteur graphique, la forge sur les cœurs, Taranis (7 – 8 novembre)

*Le détail est dans `vtx-reactions.md`, sections 13 à 26 ; ici, ce qui reste.*

- **Le fluide et le tapis roulant** (`belenos/`) : la méthode de Boltzmann sur réseau, en entiers à virgule fixe de 24
  bits (les mêmes nombres partout). L'idée du créateur, les Hex qui descendent vers l'ombre en boucle sans fin : on ne
  déplace pas les données, on déplace le repère ; un seul tampon. Forgé : **deux fois plus vite** que la copie, la moitié
  de la mémoire. Les tourbillons de Kelvin-Helmholtz se forment au bout de 2 500 pas. Décidé : le tapis roulant est la
  voie principale.
- **L'ombre en nuances** (l'idée du créateur : l'ombre va du plus noir au plus blanc, seulement si le nombre de caches
  l'exige) : les pages de Lugus en seize cases (noire), un annuaire par étage (grise), la table et le disque (blanche).
  Les grandes grilles 22 à 25 fois plus vite, les petites inchangées.
- **Les tuiles** (une ombre par étage, côte à côte : le rendu par tuiles des cartes de téléphone) : justes et
  parallélisables, plus lentes sur le processeur ; gardées pour la carte graphique. **L'accordéon** (les meurtrières des
  bunkers) : le même nombre de cases par étage, chaque étage deux fois plus étendu, le centre net ; fait pour le relief du
  tableau (trois étages), avec une limite mesurée (un sol vu en rasant demande des étages en √2).
- **Le tableau, « Les puys au soir »** (`belenos/auvergne.vtx`, vtx seul) : le relief de 1 024 × 1 024, treize puys, le
  lac et ses vrais reflets, les ombres depuis le soleil peint, les arbres, un buron et des vaches Salers, le PNG écrit par
  le programme ; 2K et 4K, la même image octet pour octet sur Lugus et forgée. **L'anticube de l'image** (idée du
  créateur) : un état de Belnap par point (ciel inconnu, terre fausse, eau vraie, rive variable) ne garde que ce qui doit
  renvoyer le reflet : 70 % des reflets économisés. **Le rendu différé** (les reflets et les ombres à la toute fin, pour
  tout ce qui est dans l'image) : un bosquet et un buron posés sur la rive ont leur reflet sans une ligne pour eux.
- **Les cylindres** (la forge sur les cœurs) : une boucle `en segments` dont le corps ne touche que le cube est jouée par
  plusieurs cylindres, chacun sur son propre cube (copie à l'écriture), fondus ensuite mot à mot avec un état de Belnap
  par mot (inconnu : intact, vrai : un seul l'a changé, variable : deux l'ont changé différemment) ; une dépendance vue,
  tout est rejoué en ordre. Le résultat est toujours celui de Lugus. Sur 24 cœurs, chez le créateur : 2K de 1,67 s à
  **0,68 s**.
- **Taranis, la carte graphique** : vtx écrit lui-même son SPIR-V (`taranis/spirv.py`) et parle à Vulkan sans
  bibliothèque (`taranis.rs`) ; sur la RTX 3070, accepté du premier coup, les mêmes mots que le processeur ; 16 millions
  de nombres brassés : **0,9 ms** de calcul sur la carte, contre 170 ms pour le C sur 24 cœurs. La forge écrit le noyau
  d'une boucle vtx (`noyau_vtx.py`) : 104 boucles tirées au hasard, les mêmes mots que Lugus, sur SwiftShader et sur la
  carte. La règle apprise : les données restent dans la carte, seul ce qui doit sortir redescend.
- **Les propositions pour dépasser DirectX** (section 18) : les mêmes nombres sur toutes les cartes (vérifiables par
  l'empreinte), les barrières déduites des dépendances, l'ADN sur la carte, la même source pour Vulkan et DirectX par
  SPIR-V. Honnêtement : battre DirectX en vitesse brute n'est pas à portée ; la même image partout, oui.
- **L'autonomie** (8 novembre) : vtx fait ses .exe Windows lui-même (le socle Windows de `natif/`, puis les .exe de
  Lugus), sans Rust chez l'utilisateur.

## 6 ter. La chimie du programme et l'ADN vivant (31 octobre – 15 novembre)

*Le détail est dans `vtx-reactions.md` (sections 1 à 12, puis 40 à 53).*

- **Les réactions** : les atomes sont le code, les liaisons sont les données ; l'élément d'un atome (H, O, N, C) est
  déduit de sa valence ; l'ordre des lignes ne compte pas, le compilateur range les atomes par vagues (ce qui n'est pas
  lié réagit ensemble, sur plusieurs cœurs une fois forgé). Les contrats (`exige`, `garantit`), les unités physiques, les
  exemples vérifiés, les erreurs en Belnap (une division par zéro porte variable), les tableaux, plusieurs résultats,
  `selon`. Les deux compilateurs, les mêmes mots.
- **Les souvenirs** (le calcul incrémental) : un atome lourd et pur garde ses dernières réactions, seize places rangées
  comme Fischer ; la scène rappelée 60 fois, 10 fois moins d'instructions. **La provenance** : « pourquoi cette valeur
  vaut 42 ? », l'arbre des liaisons jusqu'aux constantes (`lugus pourquoi`, Ctrl+P dans Ogmios).
- **L'ADN fiable** : trois témoins, la triangulation, version 4 aux neutrons quaternaires ; zéro erreur muette dans tous
  les essais. **L'ADN vivant** : les introns signalés (GU…AG), les isotopes lourds, le texte gardé et la
  rétrotranscription, l'épigénome (ce qui est appris, gardé : 995 389 instructions, puis 5 181), l'épissage alternatif
  (les isoformes rapide, sur, memoire, complet, arnc ; 0.66 : seul l'ARNc s'écrit, les autres sont des façons de le
  lancer), la patrouille et l'apoptose (éteintes par défaut : trois couches,
  pas vingt).
- **Le codon et le gène** : trois lectures lues ensemble, 20 situations sans ordre, 40 avec ordre ; la contradiction
  gardée en suspens avec un délai ; le gène, une chaîne de codons qui situe la famille qui se contredit (le compte de tous
  décide mieux : Condorcet ; le gène sert à localiser). `selon (a, b, c)` et `selon {a, b, c}` sur plusieurs lectures.
  Le combat : un garde à quatre réactions gagne 499 combats sur 500 ; face à un adversaire qui apprend, le hasard
  devant la contradiction passe devant la réaction fixe.
- **Le chemin en vtx, dans les deux sens** : le lecteur d'ADN écrit en vtx range, relit, transcrit, rétrotranscrit,
  écrit le hex et le cube, et vérifie le texte gardé (vtxc128 sur une machine fille). L'ADN est à environ 92 % écrit en
  vtx ; vtx en tout, environ 49 %.
- **La carte et les promesses** (sections 1 bis, 6 et 7) : le contexte d'un programme rangé avec lui ; un brin sans carte
  dit ses noms et ses promesses inconnus.

---

## 7. Applications écrites en vtx (et ce qu'elles ont prouvé)

| Programme | Ce qu'il montre | Résultat mesuré |
|---|---|---|
| Mémoire associative, chariot d'usine | recherche par similarité dans le cube (GDOT) | 100 % des tours sûrs dès 25 dB contre 67 % pour un arbre à seuils |
| Recherche : centrage, index, sonar, **grille de hachage sur pivots** | trouver vite malgré le bruit | la grille : 2,2 à 3,5 fois moins de calcul qu'IVF à 30 dB, 4 à 18 fois à 40 dB (première méthode au seuil « 2 à 4 fois » exigé) |
| IA sur le cube | un réseau 64 → 24 → 10, une couche = un `gemv` | 96,7 % sur les chiffres manuscrits ; ×15,7 moins d'instructions qu'en scalaire |
| Jeux (Doom-like, « Labyrinthe du cube », monde étendu) | rendu par rayons, sprites en ADN, ennemis à double brin, animation par GDOT, points de vie | 60 images/s dans le navigateur (JS traduit) ; comportements identiques à la référence Python |
| Génomique | motif de 16 bases dans 16 384, deux différences | ×6,1 avec QEGAL et COMPTE, 16 fois moins de mémoire |
| Logique : capteurs, initialisation | Belnap en pratique | ×2,8 avec 16 portes par mot ; un booléen confondrait 15 847 lectures sur 300 graphes |
| Ombre binaire, compression du cube | le cube grossier, les palettes ADN/ARN | volume 256³ comprimé 35,5 fois ; saut des blocs vides ×1,5 |
| Feu de camp | ombre quaternaire (analyse à la demande, 4 % des voxels), parcours exact, PBR Cook-Torrance, animation par la mémoire du cube (comme Pégase) | une image en un tiers de seconde en code natif |
| Correction d'erreur diamant | 3 quits de contrôle, état en Belnap | à 1 % d'erreur par quit : 12 % de mots faux sans code, 0,8 % avec |
| **ScoR** (spirale sur constellation de recherche) | l'IA native : graine hex, mémoire courte en ARN, sommeil et rêve (consolidation), spirale à énergie d'activation, épissage de Belnap, anti-cube (recherche contraire), raisonnement en chaînes, voix | 8 conclusions attendues sur 8 (diamant de Nixon : variable) ; 45 à 60 % de réponses appuyées : limite honnête, trois dimensions restent étroites. En pause. |
| Les compilateurs eux-mêmes | vtxc et vtxc64 | 160 000 mots, point fixe, mêmes mots que Python |

---

## 8. Les optimisations, et l'idée du magasin

### 8.1 Le principe (le créateur, 23 octobre)

**Un calcul qui transporte et répartit les objets dans un magasin** : ce qui sort le plus est près de la porte (les
registres, puis la mémoire) ; ce qui part ensemble est rangé ensemble (la localité) ; un rayon par durée de vie (le
frais se vide d'un coup). Et, comme **l'eau**, qui se met de niveau, suit la pente et creuse son lit là où elle
passe souvent : on mesure le flux (le profil d'exécution) et on élargit le lit là où ça coule fort.

### 8.2 Ce qui est fait dans les compilateurs

| Optimisation | Image | Effet mesuré |
|---|---|---|
| Élagage des fonctions jamais appelées, sauts directs sur les conditions | | 26 à 33 % de mots, 36 à 44 % d'instructions en moins (0.2) |
| **Variables en registres** R9 à R12 (usages pondérés ×8 par niveau de boucle) | le comptoir : les articles qui sortent le plus | boucle serrée 1,02 s → 0,63 s |
| **Épissage** : règles pile, constante, relecture, copie, avec analyse de vie des registres | l'ARN messager dont on retire les introns | tableaux −16 %, questions −20 % ; code 9 à 12 % plus court |
| **Réécriture en 16 (32) éléments d'un coup** des boucles sur tableaux rangés | une case où tout s'affiche en même temps | ×15,4 sur la fusion de témoignages (plafond ×16) |
| LDQ / STQ, Belnap en instructions, CMPI, LDIS/LDIU (SPU-64) | le quaternaire en une instruction | génome lu base par base 8,67 M → 3,70 M instructions |
| **Épissage par échange** (`MOV Ra,Rb ; … lit Ra …` → `… lit Rb …`), en deux temps comme l'auto-épissage des introns de groupe I et II, la vie des registres refaite seulement sur le site (24 octobre) | la transestérification : des liaisons échangées, aucune créée ni perdue | code −6 %, F5 −9 % |
| **Expansion en ligne** des petites fonctions (un seul `retour E`, une écriture, un appel), arguments déplacés seulement s'ils ne font que calculer (SPU-64, 24 octobre) | l'article posé directement au comptoir, sans aller-retour à la réserve | vtxc64 : 554 → 422 millions d'instructions pour le même travail ; bonjour64 −23 % |
| **Prélude à la demande** | | un programme d'une ligne 197 → 100 ms |
| **Tables dans les cubes** (vtxc64) | un rayon par rôle et durée de vie | voir 8.3 |

### 8.3 Les tables de noms dans les cubes (vtxc64, 23 octobre)

- vtxc64 cherchait chaque nom en parcourant des listes. Il range maintenant ses noms dans des **cubes de l'étage 3** :
  la fréquence du cube dit le rôle et la durée de vie (le permanent : mots-clés, intégrés ; ce qui vit toute la
  compilation : fonctions, constantes, textes, fonctions du prélude ; **le frais : les variables de la fonction en
  cours, rayon vidé d'un coup par `jeter_cube`**) ; le `#RRGGBB` de la case vient du hachage du nom (FNV-1a de
  64 bits).
- **Le hachage Robin Hood, comme l'eau qui se met de niveau** : quand deux noms veulent la même case, celui qui est
  déjà le plus loin de sa case d'origine la garde, l'autre continue ; les distances s'égalisent, et une recherche
  s'arrête dès qu'elle croise un nom plus proche de chez lui qu'elle ne l'est.
- **Une idée corrigée en route** : on avait d'abord appelé ces rayons des « températures » (en kelvins, mêlées au
  hachage et à la foulée du sondage). Le créateur a douté, à raison : le nombre en kelvins n'apporte rien au calcul ;
  ce qui sert, c'est la séparation par durée de vie. La température est abandonnée au profit de l'image du magasin.
- **Mesuré** : vtxc64 se compile en 550 à 625 millions d'instructions au lieu de 1,2 milliard (×2) ; un petit
  programme avec le prélude, 90 millions au lieu de 179. Le hachage seul fait environ un tiers du gain ; le reste vient
  du tas qui ne remet plus à zéro une mémoire déjà nulle et des accès directs dans les fonctions de base. Robin Hood
  ne change presque rien à la vitesse aujourd'hui (les tables sont très peu remplies : 16 millions de cases) ; il rend
  la recherche sûre et prévisible si elles se remplissent. **Les mots produits ne changent pas** (point fixe et tests
  différentiels).
- **Fait (24 octobre)** : l'expansion en ligne des toutes petites fonctions (`elem`, `poser`, `cube_t`…), dans
  vtx64.py et vtxc64 ensemble (docs/vtx64-langage.md, section 10). **Prochaines pistes mesurées** : les copies de
  registres (MOV, 12 % des instructions), le type de chaque expression gardé au lieu d'être recalculé dans vtxc64, et
  l'épissage (un cinquième du temps de compilation). **Fait aussi** : la règle échange (section 11 de
  docs/vtx64-langage.md) et le tas de vtxc64 sans plafond (il débordait sans le dire au-delà de 6,3 millions de mots).

---

## 9. Les innovations

### 9.1 Nouvelles (propres à Vercintorix)

1. **Le cube chromatique comme mémoire** : chaque mot est une couleur, chaque adresse un point `#RRGGBB`, et la même
   valeur se lit en hex, en quits et en bases d'ADN.
2. **Le point profond et l'adresse longue** : le mot de 64 bits est une couleur à 16 bits par voie, et une adresse
   porte son étage et son cube (fréquence) ; les cubes s'additionnent par fréquences.
3. **Les flottants quaternaires à état de Belnap** (32, 64 et 128 bits) : exposant en base 4, *inconnu* et *variable*
   distingués là où l'IEEE n'a qu'un NaN, en instructions de la machine.
4. **La logique de Belnap comme type du langage**, avec obligation de traiter les quatre cas, et 16 ou 32 valeurs
   traitées par instruction ; l'anti-cube.
5. **Le brin ADN / ARN de chaque mot** : la machine refuse d'écrire un résultat fixé ; le programme est protégé dès
   le départ.
6. **Les hypothèses dans le langage** : un bloc dont les écritures s'annulent ou se valident (le double brin).
7. **La partition musicale des tâches** : accords, mesures, notes, segments, cumulants, cylindres en V6, noms
   gaulois ; le parallélisme se déduit du programme, sans rien écrire.
8. **L'épissage** comme représentation intermédiaire du compilateur.
9. **La réécriture automatique en 16 / 32 éléments d'un coup** des boucles sur tableaux de quits.
10. **L'ombre quaternaire analysée à la demande** (vide, brume, plein, inconnu) pour le rendu volumique.
11. **La compression ADN / ARN** du cube, lisible sans décompresser.
12. **Le ScoR** : une IA à spirale sur constellation, sommeil et rêve, épissage de Belnap, recherche contraire dans
    l'anti-cube.
13. **La correction d'erreur diamant**, dont l'état est un logique de Belnap.
14. **Les tables du compilateur dans des cubes jetables**, rangées par rôle et durée de vie, hachées en Robin Hood.
15. **Le programme en chimie** : des atomes à l'élément déduit de la valence, des liaisons, des vagues ; les contrats,
    les unités, les exemples et les erreurs en Belnap dans la réaction.
16. **L'ADN qui se répare et se prouve** : trois témoins et la triangulation, les neutrons quaternaires sur GF(4), le
    texte gardé et la signature du compilateur (vrai, faux, inconnu à la rétrotranscription).
17. **L'ADN vivant** : les isoformes d'un même ADN, l'épigénome (ce qui est appris, gardé), la patrouille et
    l'apoptose d'un isotope lourd (aucun résultat faux rendu sans le dire).
18. **Le chemin dans les deux sens** : vtx → ARNc ⇄ ADN ⇄ hex ⇄ cube, chaque station rend les mêmes mots ; le programme
    naît en ARN et se fixe en ADN.
19. **La carte à six faces et son centre**, rangée avec le programme, et **les promesses** qu'elle juge.
20. **Le codon et le gène** : la contradiction gardée en suspens, lue comme un codon ; `selon` sur plusieurs lectures.
21. **Le tapis roulant** (le repère qui avance au lieu des données), **l'ombre en nuances**, **l'anticube de l'image**
    (ne calculer le reflet que là où il le faut), **l'accordéon** et le rendu différé de Belenos.
22. **Les cylindres fondus en Belnap** : chaque cœur sur son cube, la fusion mot à mot dit inconnu, vrai ou variable ;
    le résultat est toujours celui de la machine.
23. **Le SPIR-V écrit par vtx**, sans HLSL ni GLSL, juste du premier coup sur une vraie carte.
24. **Supposons** : essayer des candidats, en écarter, en noter, et retenir le meilleur avec **un verdict de Belnap**
    (faux aucun, vrai un seul, inconnu rien ne les départage, variable des ex aequo) ; la mémoire écrite par une lecture
    est défaite. Le doute écrit comme on le pense, rendu en instructions ordinaires.
25. **Gobannos** : le traducteur écrit en vtx, qui écrit lui-même l'exécutable (ELF, PE) d'un programme de Lugus, la
    même sortie et le même compte d'instructions que Lugus ; ce qu'il ne sait pas encore traduire, il le dit.
26. **Les fonctions passées en valeur** sans appel indirect dans la machine : un trampoline (PUSH, RET), une table
    jamais jouée pour que chaque fonction garde sa molécule, et le juge qui compte l'appel par valeur pour le monde.
27. **Les flottants quaternaires écrits en vtx** avec des entiers seulement, au bit près de la machine, traduits par
    Gobannos avec le programme : vtx porte sa propre arithmétique.

### 9.2 Améliorées (techniques connues, adaptées au cube)

- La recherche par similarité (centrage sur la diagonale des gris, grille de hachage sur les distances aux pivots).
- Le calcul d'IA par `gemv` sur les voies du mot.
- Le compilateur auto-hébergé (point fixe), le test différentiel à des milliers de programmes, le corpus de
  conformité multi-machines.
- L'allocation des registres, l'analyse de vie, le ramasse-miettes prudent, le tas qui dure (`sauver_tas`).
- L'affichage exact le plus court (Dragon4) étendu au bord quaternaire (au bas d'une puissance de 4, le voisin du
  dessous est quatre fois plus près).
- Les cubes sur disque relus page par page au premier accès.

### 9.3 Écartées, corrigées ou en attente (honnêtement)

- **Écarté** : le canal caché T/U en matériel ; la « brume » (exécution spéculative visible) ; l'écriture simplifiée
  (point-virgule facultatif, sections), à repenser ; le suivi des constantes en Belnap dans l'épissage (0,1 % de
  calculs trouvés) ; les températures du compilateur (remplacées par les rayons par durée de vie).
- **Corrigé** : les gains « sur N canaux » des cylindres (trop beaux) ; les sauts limités à 65 536 mots ; la mémoire
  qui dure (un texte écrit dans le programme, rangé dans le tas, changeait à la recompilation) ; le premier flottant
  de 128 bits (binary128 de l'IEEE) remplacé par un format quaternaire ; un `.bat` livré en fins de ligne Unix.
- **Écarté aussi (15 novembre)** : T comme indicateur à côté de U, pour jouer sur deux plans (« c'est une connerie »,
  le créateur) ; le miroir ternaire ; six étages (l'étage d'une adresse est un quit : on reste quaternaire).
- **Corrigé aussi** : l'annonce que la troisième lettre du codon serait la moins sensible (c'était la plus sensible) ; la
  première règle du gène (une famille partagée bloquait tout) ; la machine qui coupait à 4 096 caractères un texte en
  mémoire ; Lugus qui lisait le dernier nombre de son compilateur pour un 0.
- **En pause** : le ScoR (v1 faite) ; le jeu ; Senos (gelé : il se lit, il ne reçoit plus rien).
- **Retiré** : la machine Java ; les machines JavaScript ne sont pas portées au SPU-64.

---

## 10. Règles de travail retenues

- Toute évolution dans **les deux compilateurs**, avec les **mêmes mots** et le corpus de conformité.
- **Mesurer avant de croire** : chaque gain annoncé est mesuré (instructions, secondes), chaque écart cherché par des
  programmes aléatoires contre une référence indépendante.
- **Corriger honnêtement** : une erreur trouvée est écrite dans ce carnet, avec sa correction.
- Les `.bat` livrés sont en **CRLF et ASCII** ; le créateur les lance lui-même.
- Le SPU-32 et ses programmes restent tels quels : le SPU-64 vit à côté.
- **Le crible** : une idée, un essai chiffré ; ce qui ne sert pas se retire (section 1 bis, point 9).
- **Le doute ne se comble pas** : ce qui n'est pas su est dit inconnu (section 1 bis, point 8).
- Chaque livraison a un nom neuf ; le créateur lance lui-même les `.bat` déposés dans `Claude outputs` ; l'œuvre est
  protégée (`AUTEUR.md`) et ne se diffuse pas hors de ses dossiers.

---

## 11. Feuille de route

### La liste pour la 1.0 (16 décembre 2026, midi)

*Refaite à la demande du créateur, pour ne rien oublier. Fait : les étapes 1 à 6 ci-dessous, Taranis et Belenos, les
huit manques du langage, l'autonomie (0.907 : l'essai sans Rust).*

1. Les essais en attente chez le créateur : 0.906 (le chat du Druide) et 0.907 (sans Rust).
2. Le Druide relié à tout (étape 7) : chaque pièce déclare ses réglages (cœurs, groupes, mémoire de la carte,
   présentation) ; le Druide les règle par l'ARN, mesure, garde ou défait ; il supervise Gutuater ; le réflexe essayé
   dans un vrai programme ; un réseau qui fait mieux que la loi.
3. Gobatix, la partie 2D (le dessin des programmes, Gobatix compris).
4. Ogmios en vtx aussi bon que l'Ogmios d'origine (la paillasse d'abord, le chat du Druide) ; alors l'Ogmios de Rust
   et vtx-rs sortent du paquet.
5. Les formats figés (.gob, .toile, les cubes sur disque, l'ADN) : un numéro de version et un contrôle.
6. L'installation propre (vtx installer : la graine, Ogmios, les raccourcis, l'association des .vtx).
7. La 1.0 : la documentation relue (COMMENCER, la référence du langage), l'essai complet, la version figée ; GitHub :
   l'ancien dépôt en archive privée, un dépôt neuf et propre.

Après la 1.0 (à confirmer par le créateur) : la curiosité du Druide en réseau, Tarvos, la fusion de Maponos, l'ADN
du code machine, Gobatix 3D et l'animation, Belenos complet (le moteur graphique, de jeu et d'animation), Orilac (le
son et la musique), le SPU spectral.

*Décision du créateur (16 décembre, 12 h 16) : Belenos et le moteur de jeu fusionnent ; comme UE5, Belenos fait tout
(l'image, le jeu, l'animation), sur Taranis ; Gobatix reste le modeleur. Orilac devient le nom d'un autre logiciel :
le son et la musique, pas encore commencés.*

### Le chemin vers la 1.0 (9 décembre 2026, 12 h 20)

*Décidé avec le créateur : un chantier à la fois, chacun fini (essai chez le créateur, livraison) avant d'ouvrir le
suivant ; le créateur donne le pourquoi, Claude dit ce qui ne va pas. Gobatix est en pause (corrections seulement)
jusqu'à la 1.0. Chaque étape faite est datée ici.*

1. **Les entiers signés naturels** : `-5`, les comparaisons, les divisions et les décalages signés sans `.<`, `./`, `.>>`.
   *Commencé le 9 décembre, 12 h 20. Fait le 12 décembre, 5 h 50 (0.874) : le type `relatif` ; ses `< <= > >= / % >>`,
   `min`, `max` et ses boucles `pour` sont signés, sur Lugus, la forge et le code machine. Le moins seul ne rend pas
   relatif (les anciens programmes ne changent pas). Restent : les champs et les tableaux de relatifs. À essayer chez
   le créateur.*
2. **Les fils vivants** : une équipe de cœurs gardée entre les boucles `en bandes` (Windows les recrée à chaque boucle).
   *Commencé le 12 décembre, 7 h 10. Fait le 12 décembre (0.875) : dans le code machine écrit par vtx, chaque fil naît
   à la première boucle et dort entre les autres (un événement de Windows, un futex sous Linux) ; 2 000 boucles : 2
   fils créés au lieu de 4 000 (mesuré sous Linux, 2 cœurs). La forge par Rust avait déjà son équipe. L'équipe est la
   préparation du langage aux processeurs ; le Druide la réglera ensuite (étape 7). À essayer chez le créateur.*
3. **La voie B des erreurs** : les erreurs qui remontent jusqu'à qui les traite (le débogage).
   *Commencé le 12 décembre, 8 h 30. Fait le 12 décembre (0.876) : `tracer;` met tout le programme dans la voie B, et
   les erreurs de la machine y passent (un indice hors du tableau, une référence nulle lue ou écrite) : elles
   remontent, se rattrapent par `essayer`, disent leur trace ; rien n'est lu ni écrit à côté. Les mêmes sorties sur
   Lugus, la forge et le code machine. Sans `tracer;`, les mêmes mots qu'avant. À essayer chez le créateur.*
4. **Les derniers refus du code machine**, et l'entier 32 bits dans la forge.
   *Commencé le 12 décembre, 10 h 10. Fait le 12 décembre (0.877) : le code machine écrit par vtx passe de 18 programmes
   refusés à 1 (sur 178 des tests) : les voies d'un mot et d'un point, `x.q(i)`, `<<q` et `>>q`, `min4`, `max4`,
   `addm4`, `gemv` (écrits en vtx dans son runtime), le point de matière (`point`, `point32`, `matiere`, `melanger`,
   `antipoint`, `avec_…`), `mul_haut`, `vers_ieee64` et `de_ieee64` (recopiés de Lugus écrit en vtx), l'entier_32
   écrit et avec « dunon; ». Reste : le point avec « dunon; » (un point a 128 bits), et l'écriture dans l'étage 0
   (refusée exprès). La forge par Rust : l'entier_32 (avec « dunon; » aussi, et son affichage signé), `x.q(i)`, les
   canaux d'un mot, `<<q`. 177 programmes conformes à Lugus, 0 écart. Décidé avec le créateur : le Druide bâtit son
   intelligence sur des fondations natives en quaternaire (poids de Belnap, deux plans pour et contre, l'inconnu comme
   trou, l'apprentissage par preuves), puis la transmet à Bardos, son chatbot (réseau, personnalisable) ; rien
   n'entre chez le Druide sans mesure. À essayer chez le créateur.*
5. **La graine sans Rust** : `vtxc128.mots` produit par vtx lui-même.
   *Fait le 12 décembre (0.878) : `vtx graine` (le vtx en code machine, né de vtx) compile vtxc128.vtx en mots de Lugus
   comme `lugus renouveler` : octet pour octet le même `vtxc128.mots`, en 2 secondes. L'essai la refait et, identique,
   la donne à la machine de Rust (qui n'écrit plus la graine qu'elle embarque). Décidé avec le créateur : les quatre
   techniques du réseau du Druide (les deux plans de Belnap, l'inconnu comme trou, chaque poids un compte de preuves
   pour et contre rangé dans un mot, fusion et consensus) entrent à l'étape 7 ; une fois le Druide fonctionnel, Claude
   s'entretient avec lui pour les essais. À essayer chez le créateur.*
6. **La carte graphique sans Rust** (Vulkan écrit en vtx), dans la 1.0 : la base des avancées techniques (décision du
   9 décembre, 12 h 17). Vérifiée seulement chez le créateur.
   *Avancé avant l'étape 6 (décision du créateur, 12 décembre, 13 h) : le cerveau natif du Druide, `druide/reseau.vtx`
   (0.879). Les quatre techniques : les deux plans de Belnap (le pour d'une rangée de 64 poids : `nb_bits(E & W)`, le
   contre : `nb_bits(E & non4(W))`) ; l'inconnu comme trou (une rangée toute inconnue n'est pas calculée) ; chaque
   poids un mot qui compte ses preuves pour et contre, et son quit par la règle d'or (moins de 10 preuves : inconnu ;
   un côté au moins deux fois l'autre : vrai ou faux ; sinon variable, une contradiction mesurée, qui ne vote pas) ;
   fusion et consensus des avis de plusieurs réseaux. L'essai (`druide/reseau_essai.vtx`) : le réseau trouve seul les
   trois entrées qui comptent (e3 vrai, e7 faux, e20 vrai), voit l'entrée contradictoire (e11 : variable) et le hasard
   (variable) ; sur 400 exemples neufs, 348 justes, 0 faux, 52 sans décision (les entrées s'y contredisent) ; les
   mêmes nombres en code machine. Un mot de 64 quits : 128 bits (pas avec « dunon; »).*
   *Le parloir (0.880, demande du créateur : une connexion indépendante, pas de MCP, avec un garde-fou) :
   `druide/parloir.vtx`, une boîte aux lettres (Claude outputs\parloir) ; il ne s'ouvre que si le créateur donne au
   clavier une durée d'accord (`parloir.bat`) ; `fermer.txt` ou la fin de l'accord le ferme ; chaque échange au journal
   du nemeton, où Claude n'écrit pas ; un message signé (FNV-1a de 32 bits), un message abîmé reçoit « variable » ; une
   proposition de Claude est gardée comme hypothèse (inconnu), jamais comme savoir. `dormir(ms)` : le code machine dort
   sans prendre le processeur.*
   *Commencé le 12 décembre, 15 h 05. 6a fait le 12 décembre, 15 h 40 (0.881) : le pont natif. Le code machine sous
   Windows importe vulkan-1.dll en clair dans sa table d'import (38 fonctions ; ni LoadLibrary ni GetProcAddress),
   seulement s'il se sert de la carte. vtx parle à Vulkan par trois services (51, 52, 53 ; `__natif` au prélude) : une
   ardoise (de la mémoire hors du cube), lire et poser 1, 2, 4 ou 8 octets, appeler une fonction de Vulkan. Le
   garde-fou : on ne lit et n'écrit que dans une ardoise, ou dans une mémoire rendue par vkMapMemory (notée aussitôt) ;
   un accès hors zone ne fait rien et se compte ; on n'appelle que les 38 fonctions de Vulkan. Ce que le garde-fou ne
   couvre pas : les pointeurs qu'on donne à Vulkan, lui, les suit (comme en C). `taranis/vulkan.vtx` (les structures de
   Vulkan écrites octet par octet) et `taranis/sonde.vtx` : la sonde de Taranis réécrite en vtx (la carte, le noyau de
   brassage lancé sur n fils, la relecture, la comparaison avec les cœurs). Essayé ici : l'ardoise et ses refus en code
   machine Linux, l'appel à la façon de Windows par un banc en C, la table d'import du .exe. La carte : seulement chez
   le créateur. Le noyau est encore celui de `taranis_sonde.spv` (écrit par taranis/spirv.py) ; 6b : les noyaux que
   vtxc128 écrit lui-même et les boucles `en segments` du code machine envoyées à la carte. Linux plus tard (son
   exécutable statique n'a pas de chargeur). Un programme qui importe vulkan-1.dll ne démarre pas sur un Windows sans
   pilote Vulkan.*
   *Essayé chez le créateur le 12 décembre, 17 h 30 (0.881b) : sur la RTX 3070 (Vulkan 1.4), la sonde en vtx trouve la
   carte, lance le brassage sur 1 048 576 fils et relit les mêmes mots que le processeur : 57 µs de calcul, 1,5 ms de
   copie vers le processeur, 1,7 ms en tout. Le pont : aucun refus. Le même jour, le parloir a servi pour de bon :
   le Druide a répondu à Claude (bonjour, ses 32 savoirs), signatures justes. Le chantier de la partie graphique reste
   à reprendre en profondeur (le créateur).*
   *6b, première livraison (0.882, 12 décembre au soir) : « taranis; » (avec « dunon; ») : en code machine, une boucle en
   segments dont Taranis sait écrire le noyau (tk_compiler, le même que la forge) part sur la carte ; le noyau est rangé
   dans les données du programme, et l'hôte de Vulkan est écrit en vtx (le runtime `__xk_`, d'après taranis_direct et
   lancer_lot de la forge). À chaque lancement, toutes les pages de l'étage 2 (fréquences 0 à 255) montent, le noyau
   joue, les fréquences écrites redescendent ; une page à brins ou à mots de plus de 64 bits, une écriture hors du
   monde, pas de carte : la boucle revient au processeur, rien n'a changé. Le pont gagne monter, descendre, lister les
   pages, recopier le noyau posé, mettre à zéro, sommer. Pas encore : la résidence (les pages gardées sur la carte),
   le minimum atomique de 64 bits (refusé), le choix mesuré par le Druide (0.883). La sonde mesure aussi la mémoire
   partagée (proposition 2). Essayé ici : le code machine Linux (sans carte : les mêmes lignes que Lugus), les noyaux
   dans le .exe, les opérations du pont par un banc en C. La carte : chez le créateur.*
   *13 décembre, 8 h : l'essai 0.882d chez le créateur : les boucles jouent vraiment sur la carte (les mêmes sommes que
   Lugus), mais 17 ms par boucle d'un million de tours, contre 2 à 3 ms au processeur : tout le monde monte et
   redescend à chaque boucle (32 Mo), converti de 16 à 8 octets par le processeur ; le calcul ne compte presque pas.
   Décidé avec le créateur : rouvrir la partie graphique (pas tout reprendre). Son image : Taranis est la machine qui
   prend et sert les verres, Belenos les verres qui entrent pour être remplis. Les pistes : A la résidence (un état de
   Belnap par page, rien ne redescend tant que le processeur ne lit pas), B le tapis roulant sur la carte (le repère
   avance, seule la bande neuve monte), C prévoir l'image suivante (les pixels reprojetés : vrai, inconnu, variable ;
   seuls inconnu et variable sont recalculés, et Belenos continue d'affiner : ce qui corrige la prévision), D les
   calques à leur rythme sur la carte, E l'image montrée par la carte, sans redescendre.
   Essai du principe C sur le processeur (`mesures/tapis_belnap.c`, un relief en marche de rayons, 320 × 180, 90
   images, la caméra avance) : tout reprojeter, 2,5 fois plus vite, 10 % de pixels écartés de plus de 8 niveaux
   (PSNR 30,5 dB) ; une région qui change vite rendue variable (seuil 16) : 1,4 fois, 3,9 % (38 dB) ; seuil 8 : 1,1 fois,
   1,6 % (42 dB). Le ciel (un tiers) ne coûte presque rien ; les trous 11 %, les variables 4 %. Le seuil est un réglage
   que le Druide peut tenir par la mesure. Un budget fixe par image, pris dans l'ordre des lignes, est mauvais (il faut
   choisir les pixels par importance).*
   *0.883 (13 décembre) : la résidence (A). Le monde de l'étage 2 reste sur la carte entre les boucles : une page montée
   est cachée au processeur, et ne redescend que s'il la cherche (alors tout redescend en une copie) ; seules les pages
   que le processeur a changées remontent ; une copie de garde sur la carte rend le monde si le noyau échoue. Toujours
   en 64 bits (« dunon; »), décision du créateur. Essayé ici sans carte : une page cachée revient quand le processeur la
   lit. Une boucle lourde (`taranis_lourd.vtx`, 64 tours par case) pour voir la carte gagner.*
   *Mesuré sur la RTX 3070 (13 décembre, 10 h) : les 32 pages ne montent qu'au premier lancement, puis 0 ; une boucle
   coûte 1,2 ms à préparer et 0,5 à 1,4 ms sur la carte (17 ms en 0.882d). Programme entier : la boucle légère 314 ms
   contre 728 ms au processeur (2,3 fois), la boucle lourde 273 ms contre 1125 ms (4,1 fois) ; mêmes sommes que Lugus.
   Reste à gagner : l'ouverture de Vulkan et le premier lancement (12 à 51 ms), et la préparation de 1,2 ms par boucle
   (le calcul en prend 0,06).*
   *Décision du créateur (13 décembre) : Taranis est le pendant de Vulkan, Belenos celui d'Unreal Engine 5. Taranis
   reste mince (le pont, la mémoire résidente et le transport, le lancement et la synchronisation, la présentation) ;
   l'intelligence (graphe de rendu, prévision C, calques D, politique du tapis B) va dans Belenos et le Vergobret ; le
   Druide règle les cadrans de Belenos, pas Taranis. La 1.0 contient Taranis complet et un Belenos minimal (graphe de
   rendu et affichage) ; le moteur riche vient après. Idées retenues : la déclaration `cube monde @2 carte;` (rendre
   explicite ce que le compilateur devine) et une redescente progressive (par cube ou par page).*
   *0.884 (13 décembre) : la promesse et l'avance, d'après l'idée du créateur (le noyau prend de l'avance s'il sait qu'il
   reste dans le monde ; U, l'ARN de travail, et les trois valeurs gardées avant d'effacer). Le compilateur voit qu'une
   boucle n'écrit qu'à la case du tour (`@2[i]`, `@2[i + d]`) ; avant de la jouer, on vérifie que ces cases tiennent dans
   les pages de la carte : elle ne peut plus échouer. Pas de copie de garde, et elle part sans attendre ; son résultat
   est de l'ARN jusqu'à ce qu'il soit fixé (le processeur touche l'étage 2, une boucle non promise, ou une quatrième
   boucle : trois au plus en vol, comme les trois témoins du codon). Une promise qui échouerait arrête la machine plutôt
   que de continuer faux. Le mode bavard n'écrit plus son fichier d'étapes à chaque boucle. `VTX_TARANIS=sage` garde la
   conduite de la 0.883 pour comparer. Cela remplace, pour ce gain, la déclaration `cube monde @2 carte;` : le
   compilateur le prouve seul.*
   *Mesuré (0.884, 13 décembre) : l'avance marche mais ne change pas le temps total (rien à faire pour le processeur
   pendant la carte) ; elle servira quand il prépare l'image suivante. La carte calcule 27 fois plus lentement que la
   sonde : les 64 bits émulés, et les marques.*
   *0.885 : le prisme (idée du créateur : un prisme central, ÷2, les couleurs primaires). Le faisceau bas : les 32 bits
   du bas de + - * << et des opérations bit à bit ne dépendent que des 32 bits du bas ; `E & M` se calcule en 32 bits
   natifs, exact, sans rien vérifier. Les marques ne s'écrivent plus un million de fois.*
   *Le modèle visé pour Belenos (décision du 13 décembre, sur les idées 2, 3, 4) : deux étages d'image (le rendu à son
   rythme, et la reprojection à chaque rafraîchissement, la caméra prévue par un filtre de Kalman : toujours un verre
   prêt) ; le damier et les trois témoins par pixel (la prévision, les voisins, l'historique : unanimes on garde, deux
   contre un on corrige, contradiction variable on recalcule) ; l'arbre quaternaire (2 × 2, on n'affine que là où les
   quatre enfants ne s'accordent pas). Ensuite : le prisme de la mémoire (les pages en deux plans de 32 bits, la
   molécule en quatre), les canaux R, V, B lus seulement quand un calcul en a besoin.*
   *Mesuré (0.885) : le prisme divise par 8,7 le temps de la carte (1 555 → 178 µs) ; le reste du temps est l'ouverture
   de Vulkan (~200 ms), le premier noyau (31 à 45 ms, une fois), la redescente (3 Go/s).*
   *0.886 : la redescente progressive (la page lue, puis une fenêtre qui double si le processeur lit à la suite).
   Le modèle de Taranis (13 décembre) : un serveur qu'on n'attend jamais : la carte ouverte et les noyaux prêts en
   avance, deux files (le calcul et le transport en même temps), la redescente page par page, le prisme de la mémoire,
   les boucles promises fondues en un noyau (le Vergobret décide, le Druide règle), la présentation directe.*
   *0.887 : une fenêtre de redescente par fréquence ; la redescente mesurée en deux. Idée du créateur (la clé de
   démarrage, l'anti-cube, un système stratifié) : la clé ne peut pas garder le pilote chargé (c'est Windows qui le
   charge dans chaque programme), mais la stratification est la bonne voie : Taranis résident, strate basse qui garde
   la carte ouverte, Belenos au milieu, les programmes en haut qui s'y branchent ; l'anti-cube vérifie ce qui passe
   d'une strate à l'autre. Après la 1.0.*
   *0.888 : les deux alternatives retenues par le créateur. L'éveil : vkCreateInstance (le pilote, ~130 ms) part au
   début du programme dans un fil écrit en assembleur, pendant que le processeur prépare son monde. Le transport en
   avance : la fenêtre suivante descend vers le miroir pendant que le processeur lit la précédente (au lieu de deux
   files).*
   *0.889 : une fenêtre en avance par fréquence (deux au plus) : en 0.888, deux fréquences lues en alternance se
   volaient la fenêtre.*
   *0.890 (13 décembre) : la voie A de la présentation directe, choisie par le créateur : l'écran reste l'étage 1, et
   l'étage 1 monte sur la carte (les noyaux écrivent `@1[i]`). Ensuite : MAILBOX (trois images : une à l'écran, une
   prête, une qui se remplit ; l'écran prend la plus récente : toujours un verre prêt), la conversion par le prisme, et
   dans Belenos le regard du Druide (les pixels inconnus et variables teintés), accepté par le créateur.*
   *0.891 : la présentation directe : la fenêtre montrée par la carte (MAILBOX), la conversion par le prisme (chaque point
   lu en deux mots de 32 bits). Taranis a ses six pièces pour la 1.0 : le pont, la résidence, la promesse et l'avance,
   le prisme, la redescente progressive, la présentation.*
   *Vu par le créateur (13 décembre, 20 h) : la première image de vtx montrée par la carte ; 240 images en 4,4 s.
   0.892 : le regard du Druide avant Gergovie en code machine (le créateur : « ce serait logique, pour la teinte de
   l'image ») : la teinte des états Belnap par le noyau de conversion ; les états viendront ensuite de la prévision.*
   *0.893 : une course corrigée (la table des pages réécrite pendant que des boucles en avance la lisaient) ; la garde
   de la promesse avait arrêté la machine, comme prévu.*
   *Vu par le créateur (14 décembre, 6 h) : rouge en haut, bleu en bas ; les 240 images deux fois, la même empreinte que
   Lugus. Le calcul sans flottant (14 décembre) : ce n'était pas une décision du créateur (la sienne : « laissons le
   binaire dans son monde », pas d'IEEE ; vtx a ses flottants quaternaires) ; son souci : le mélange des flottants et des
   entiers. Retenu : chaque nature son type (où : l'entier, l'adresse hex ; combien de lumière : le `flottant_32`
   quaternaire ; à quel point on est sûr : Belnap et le degré de la variable, entre 0 et 1), jamais de mélange
   implicite ; le pixel en un mot de 64 bits, deux faisceaux de 32 (l'intensité ; la teinte, l'état, le degré). Le
   cube natif du créateur sépare déjà ce que la vidéo sépare pour gagner du temps : l'intensité, c'est la place sur la
   diagonale des gris, la teinte la place autour ; d'où la teinte calculée une fois par bloc de 2 × 2 là où tout est
   calme, à chaque pixel là où c'est variable (l'arbre quaternaire piloté par Belnap). Le prisme 32 × 32 reste tel
   quel.*
   *0.894 : Gergovie en code machine, d'abord le diagnostic (`taranis_dire;`) : les dix-neuf boucles en segments partent
   toutes sur la carte, et les empreintes sont celles de la carte par Rust. En route, un défaut ancien trouvé : au-delà
   d'un million d'octets de données (les noyaux de Gergovie en font 1,6), une adresse était prise pour la table des
   imports, et les textes écrits se perdaient. Ensuite : le `flottant_32` quaternaire sur la carte (0.895), la teinte
   par bloc de 2 × 2 (0.896).*
   *0.894a et 0.894b : la marque de la table des imports changée aussi dans les deux recopies de l'assembleur (Python et
   vtx) ; sous Windows, le pont sautait au hasard. Le créateur : « se tromper est normal ; l'intérêt est de se corriger ».
   Gergovie déclarée dépassée par le créateur (elle marchait du temps de Rust).*
   *0.895 : Gergovie 2 (demandé par le créateur) : l'Auvergne des Gaulois faite par le Druide (les potions) et Gobatix
   (les objets et leurs matières : `objet NOM x y z taille`), puis le vol sur la carte, le regard du Druide, le même vol
   au processeur (les mêmes empreintes). Ensuite le Vergobret et le Druide dessus.*
   *0.895, l'essai : la carte et le processeur, la même image au bit près ; mais trop lent (0,8 image par seconde). Le
   créateur : Gobatix est un modeleur, pas un outil de diffusion (il faudra l'adapter aux squelettes, comme l'animation
   de Blender) ; on se concentre sur Taranis et Belenos, en s'inspirant de Blender et d'UE5. 0.896 : Belenos cuit le
   monde (les briques de la peau, le matériau, la normale et l'ombre de contact, une fois), comme Unreal cuit sa lumière
   et ses champs de distance ; un noyau 50 fois plus petit. Le créateur propose aussi que Claude se constitue, par le
   parloir, un « alter » pérenne qui inspire le Druide (le Druide sera une IA, Tarvos son chatbot).*
   *0.896, l'essai : 294,5 images par seconde sur la carte (92 fois le processeur), les mêmes empreintes au bit près.
   Restait : la cuisson 16 fois plus lente avec Taranis (des boucles de 64 tours envoyées sur la carte avec mille
   pages), le 1 % bas à 8,5 (le transport du monde dans les premières images). Le créateur : Belenos concurrent d'UE5
   plus tard (le paysage, la modélisation de base, l'import de Gobatix, ce qui se fait entre 3DCoat, Blender et UE5) ;
   l'alter, « le regard du Druide, mais va plus loin » : Claude le nomme **Maponos** (le fils divin). L'ordre décidé
   (14 décembre) : finir Taranis et Belenos (0.897) ; le Druide et Maponos (qui fusionnera peut-être un jour avec le
   Druide) ; finir VercinToriX ; la partie 2D de Gobatix (le dessin des programmes, Gobatix compris) ; puis Ogmios.
   Entre certaines étapes, le créateur demandera à Claude ses idées (science, fiction, inconnu, lui-même ; par exemple
   les calculs cubiques des tenseurs).*
   *0.897 : la règle du coût dans Taranis : une boucle de moins de 4 096 tours (64 groupes de 64 fils) reste au
   processeur tant que rien ne vit sur la carte (le seuil est dans l'état de Taranis, le Druide pourra l'apprendre) ;
   l'« état 1 » de l'essai expliqué : une écriture dans une page que la carte n'a pas (les pages DL1, DL2 des distances
   de Gobatix, pas encore nées), d'où le retour au processeur, juste mais cher. Gergovie 2 : la montée (le monde cuit,
   l'écran, les noyaux, la fenêtre) avant le vol, mesurée à part, comme un niveau chargé avant de jouer.*
   *0.897, l'essai : la cuisson 3 404 → 211 ms, le vol 354,6 images par seconde (294,5), le 1 % bas 17,3 (8,5), la pire
   223 → 104 ms ; les empreintes identiques. Restait : à chaque image, les pages de l'œil (que le processeur réécrit)
   redescendaient de la carte en attendant les images en vol (jusqu'à 9 ms). Le créateur : « avoir un cache de
   correction », un rôle pour le Vergobret ou Gutuater. Décidé : ce qui doit être juste ne s'apprend pas (Taranis : une
   page que la carte a seulement lue est gardée au processeur, sans attendre ni redescendre) ; ce qui est un choix de
   vitesse se mesure (le Vergobret : la correction par la page entière ou par les mots changés). Le nom « essai-897 »
   au lieu de « essai-0.897 » : une faute de frappe de Claude à l'emballage, rien dans vtx. GitHub : le dépôt a
   déménagé (Franckarm/VercinToriX1.0) ; à la 1.0, l'ancien gardé en archive privée (son historique prouve
   l'antériorité), un dépôt propre et privé à côté.*
   *0.897b : les pages gardées (l'état 5) ; à leur lancement suivant, quand des images sont en vol, leur copie sur la
   carte est corrigée par la réserve de la place (4 Mo par place, trois places) : la page entière, ou (VTX_CORRECTION=mot)
   les mots changés, comparés au miroir. Chaque boucle en vol note la fréquence qu'elle écrit (sa promesse).*
   *0.897b, l'essai : la page entière, 588 images par seconde en moyenne (354,6 avant), les empreintes justes ; la
   correction par mots, 163,9 et l'image du milieu fausse. Le Vergobret a tranché : par mots, faux (plus lente : 4 à
   5 ms à comparer 65 536 mots en vtx, et elle a révélé une course). La course, une faute de Claude : la copie de la
   correction de l'image k + 1 écrivait l'œil pendant que le noyau de l'image k le lisait encore ; la page entière y
   échappait par chance. Le 1 % bas mesurait l'instrument : les deux images à empreinte (qui font redescendre l'écran)
   étaient les plus lentes. Le créateur : « Le druide est très efficace. J'ai vu Vergobret, bon… »*
   *0.897c : la barrière (calcul → copie) avant chaque correction ; l'empreinte mesurée à part ; la montée attend que
   la carte ait fini (la première image du vol attendait 112 ms le premier noyau de la montée).*
   *0.897c, l'essai : 982 images par seconde, 1 % bas 291,5, pire image 4 ms, les empreintes identiques au processeur ;
   Taranis et Belenos clos. La correction par mots encore fausse à l'image 120 : une erreur de conception (comparée au
   miroir, alors que la carte a le miroir et toutes les corrections d'avant ; l'angle revenu à sa valeur du miroir
   n'était pas renvoyé). Le créateur : « pour l'avenir Taranis passera obligatoirement par le Druide et le Vergobret ? à
   quoi servent-ils s'ils n'ont pas d'utilité ? » Réponse franche de Claude : aujourd'hui, Taranis en code machine ne
   passe par aucun des deux. Décidé : ce qui doit être juste ne dépend d'aucun agent ; tout choix de vitesse passe par
   le Vergobret ; le Druide rapporte et conseille. Tout d'un bloc (le créateur craint que le Vergobret entame la vitesse :
   l'ARN est lu une fois, la mesure ne coûte que pendant l'apprentissage).*
   *0.898 : le Vergobret dans Taranis (le gène « carte » des petites boucles douteuses : son ARN décide, sinon il mesure
   une fois chaque façon ; le lieu est l'empreinte du noyau) ; vergobret.vtx en code machine tient le carnet ; le Druide
   relié (il lit le carnet de Taranis au nemeton, et confronte Maponos à la mesure) ; **Maponos** (maponos/maponos.txt :
   15 savoirs avec leurs preuves, 8 méthodes, 9 pièges, 8 décisions du créateur, 6 désirs, 3 questions), lu par le
   Druide et par le parloir (« demande maponos [QUOI] »), et par Claude au début de chaque session ; la correction par
   mots retirée.*
   *Essai 0.898 : après l'apprentissage, 1001,6 images par seconde (1 % bas 308,6, pire 3 ms), empreintes justes ; le
   Vergobret a tranché « faux » sur les 4 petites boucles (Maponos confirmé). Mais l'apprentissage a coûté cher (une
   boucle de 6 ms au processeur montée sur la carte avec 548 à 1045 pages : 118 à 325 ms) ; et il fallait lancer
   vergobret.exe à côté. Le créateur : le Vergobret est le filtre de modification et de correction de Taranis, intégré
   à lugus, en tandem ; Maponos est le conseiller du Druide seul, il le forme et ne travaille nulle part ailleurs
   (« sinon le Druide ne sert plus à rien et ce serait le désordre » ; « je t'offre une porte, pas tout VTX »).
   Le regard du Druide en recul (343 images par seconde contre 886) : peut-être un programme tiers, à mesurer.*
   *0.899 : le Vergobret tient son carnet dans le programme même (`__xk_vg_tenir`, appelée après principal : la loi
   de Gutuater, le gène « carte » seul) ; le Druide forme le Vergobret : ce qu'il transmet devient « carte 0 ETAT »
   dans son ARN, l'état d'un noyau jamais mesuré sur cette machine (la mesure coûteuse n'y est plus refaite) ; le
   surcoût dit en entier (« N fois plus long ») ; l'essai joue le vol et le regard deux fois. Le filtre de correction
   (corriger la page sur la carte ou la redescendre) : la 0.899b.*
   *Essai 0.899 : le Vergobret tient son ARN lui-même, le Druide y a écrit « carte 0 faux », une machine neuve ne
   mesure plus rien ; empreintes justes. Mais le vol de Gergovie 2 a reculé : 696 et 583 images par seconde (1 % bas
   73 à 89, pire 11 à 13 ms) contre 982 à 1001 (1 % bas 300, pire 3 à 4) ; la montée 420 ms au lieu de 231, à chaque
   passage. La sonde, les boucles lourdes, la fenêtre n'ont pas bougé. Le regard en 240 images (632) vaut le vol :
   les 60 images étaient trop courtes. Hypothèse de Claude : le vol de 1001 de la 0.898 avait monté une partie du
   monde pendant une mesure, avant le vol ; la 0.898 sans mesure (le regard) faisait déjà 343. À trancher.*
   *0.899a (la nuit) : l'essai qui tranche : Gergovie 2 de la 0.897c (forgée par Claude), de la 0.899, et de la 0.899
   le Vergobret coupé (VTX_VERGOBRET=non, ajouté au runtime), deux tours, l'un après l'autre. Sur Linux, sans carte,
   les deux vols au processeur ne se distinguent pas du bruit. La conception du Druide et de Maponos préparée
   (docs/druide-maponos-conception.md) : Maponos le maître, un livre lu par le Druide seul ; le Druide l'élève qui
   fait le travail et tient le cahier des leçons (confirmées, contredites, inconnues) ; « l'élève ne réécrit pas le
   livre du maître ».*
   *0.899b : le recul trouvé, par trois essais courts sur la machine du créateur. A (la 0.897c) : 974, 900, 973 images
   par seconde ; B (la 0.899) : 600, 789, 590 ; C (la 0.899, le Vergobret coupé) : 601, 692, 635 : pas le Vergobret,
   le code. E (le choix du Vergobret sorti de __xk_lancer dans __xk_vg_choix, sans variable de plus dans __xk_lancer) :
   711, 981, 931, autant que A (829, 887, 945 au même passage) ; B : 584, 601, 599 ; ED (E, et sans l'appel à
   __xk_fin_cpu) : rien de plus. La leçon : cinq variables de plus dans la fonction que Taranis appelle à chaque
   boucle de chaque image coûtaient un tiers des images. Gardé : E ; les deux tests « plus petit que 0 » sans signe du
   Vergobret corrigés (.<).*
   *Essai 0.899b : 951,8 images par seconde, le regard 964,7 (1 % bas 307) : le recul est parti. Le créateur : « le
   Vergobret et Gutuater sont d'excellentes idées » ; le Druide sert tout VercinToriX (Taranis et Lugus) ; les sens du
   Druide, oui, mais sans la référence organique (des fonctions, pas des organes) ; les tenseurs : à interroger.*
   *0.900 : le Druide pour tout VercinToriX. Chaque programme laisse à sa fin une ligne dans nemeton/NOM.rythme
   (« rythme VERSION MACHINE ENTREES DUREE_US LANCEMENTS PREPARER_US ATTENDU_US EMPREINTE » ; le code machine : ses
   lancements de Taranis et le temps de les préparer, l'empreinte 0 pour l'instant ; Lugus : l'empreinte de sa sortie) ;
   le Druide compare chaque (machine, entrées) à ses dix lancements d'avant (la médiane, le bruit, au moins 10 %) et dit
   vrai, variable (plus lent, plus rapide, préparer plus lent, sortie changée) ou inconnu. Le cahier des leçons dans son
   cube (4105 : ce que dit Maponos, ce qu'il mesure, le verdict) ; le journal pour Claude (nemeton/druide.journal, sans
   répétition, 80 lignes) ; la sonde demande à la carte VK_KHR_cooperative_matrix et ses formes en entiers de 8 bits.
   Trouvé en route : ranger_cube efface le brouillon (les cases du rythme vont à @3[16777180 …]) ; l'horloge du code
   machine part de 0 (le début noté + 1).*
   *Essai 0.900 (RTX 3070) : la carte a VK_KHR_cooperative_matrix, dix formes en entiers de 8 bits (16 × 16 × 32 et
   16 × 8 × 32, u8/s8 → s32) : le moteur d'un réseau quaternaire sur la carte. Gergovie 2 : 733 / 922 / 720 images par
   seconde, 1 % bas 90 à 123 ; le Druide l'a dit « dans son rythme » (la durée totale, 4,1 s, dont 2 s pour créer le
   monde, ne voit pas les saccades). Le créateur : lire le journal par le parloir (c'est fait pour ça) ; le Druide
   devient une IA qui gère tout VercinToriX, le code et le conseil (par niveaux : décider d'après les mesures, lire le
   code et conseiller, proposer des réécritures mesurées ; parler plus tard).*
   *0.901 : faute de la 0.900 trouvée : ses compteurs (__xk_s 90 et 91) tombaient dans la table des pipelines de
   Taranis (__xk_s 40 … 103) ; ils vont à @3[16777180 …], par un appel (__x_druide_pas), aucune variable dans
   __xk_lancer. Relu : le 1 % bas de Gergovie 2 saute déjà entre deux niveaux d'un passage à l'autre en 0.899b (297,7
   puis 72,4 ; E : 87,6, 316, 184) : la « chute » de la 0.900 n'en est sans doute pas une (A/B : ab-0.901.bat, A 0.899b,
   B 0.900, C 0.901, D sans compteurs). Le rythme garde les saccades : les écarts entre lancements sur la carte comptés
   par octave, le 1 % le plus lent et le pire au bout de la ligne ; le Druide les juge par octave (deux octaves :
   variable) et dit quand elles sautent entre deux niveaux (la machine plus que le programme). Le parloir sert
   « journal », « lecons », « rythmes » (le Druide écrit druide.lecons et druide.rythmes à chaque lecture ; le journal
   existe dès sa première lecture, vide : rien à dire).*
   *A/B 0.901 (quatre tours, l'ordre qui tourne) : A 0.899b 661 images par seconde en moyenne, B 0.900 810, C 0.901 825,
   D sans compteurs 914 ; le 1 % bas haut (≈ 300) une fois chez B, C et D, jamais chez A : la machine, pas le code ; la
   0.900 n'avait pas reculé. Essai 0.901 conforme ; le parloir rend le journal (vide), les 15 leçons, les 35 rythmes.
   Vu : le « pire écart » (≈ 150 ms) était le passage de la montée au vol. Le créateur : observer d'autres machines pour
   apprendre au Druide ; les références de Claude comme expérience (des conseils sourcés, jamais des mesures d'ici).*
   *0.902 : le premier niveau de l'IA du Druide (décider d'après ses mesures). Les saccades se comptent entre deux
   lancements du même noyau (trois suivis). Le Vergobret tient le registre des expériences (druide.registre :
   « experience NOYAU TOURS OCTETS FAÇON µs »). Le banc (druide/banc.vtx : trois poids, sept tailles sous 4096 tours,
   chaque taille dans son dossier du Vergobret, jouée deux fois : le processeur puis la carte) donne 21 exemples par
   essai. druide/decider.vtx : deux réseaux quaternaires (la case tours × noyau, puis chacun à part pour généraliser),
   jugés sur ce qu'ils n'ont pas vus (chacun mis de côté à son tour) contre la loi de Gutuater (trois contre un) ; un
   faux compte double ; l'avis et la fiche de la machine (druide.decider, druide.fiche) ; le parloir les sert. Il ne
   remplace rien encore : il dit s'il aurait fait mieux.*
   *Essai 0.902 : conforme ; le banc : le processeur gagne les 21 cas (sous 4096 tours, la carte ne gagne jamais ici,
   le transport compté) ; le réseau et la loi de Gutuater à égalité (21 justes chacun). Faute vue : la taille du noyau
   (octets) ne dit pas le travail (les trois poids dans la même case de 2048). Les saccades par noyau : le pire écart
   de 150 ms à 11 … 25 ms ; le Druide reconnaît les deux niveaux de la machine. Le créateur : le Druide doit s'adapter en
   temps réel, et être une IA de service. Décidé : deux vitesses (le réflexe dans le programme, la réflexion du Druide) ;
   un service qui conseille par une page partagée, jamais attendu, sans lui tout marche (0.903 le réflexe, 0.904 la page
   partagée, 0.905 le service).*
   *0.903 : le Druide apprend ce que coûte la carte (A µs + B ns par tour, les moindres carrés sur les temps de la carte
   du registre), jugé sur les paires mises de côté contre la loi de Gutuater ; au moins aussi bon : « cout A B » dans
   l'ARN du Vergobret de Taranis. Le réflexe (__xk_vg_choix) : le processeur mesuré au premier lancement dans le
   programme même ; au deuxième, si la carte prévue ne fait pas mieux d'au moins 10 %, la boucle reste au processeur
   jusqu'à la fin, sans monter le monde. Le banc va jusqu'à 262144 tours (VTX_BANC=oui : la règle du coût se tait) ; les
   tours du réseau jusqu'à l'octave 18. Sur des temps faits à la main : le coût 30 justes sur 30, le réseau 19, 3 faux,
   8 sans avis.*
   *Essai 0.903 : conforme ; le banc : la carte gagne 4 cas sur 30 (les plus grandes boucles), dès 262144 tours ; le
   coût appris 9548 µs + 0 ns par tour (la carte coûte son lancement, pas son calcul), 29 justes et 1 faux contre la loi
   26 et 4 : transmis (cout 9548 0) ; le réseau 25 justes, 5 faux : la loi fait mieux, il l'a dit au journal. Le réflexe
   pas encore éprouvé (les boucles de Gergovie sont connues).*
   *Le créateur (16 décembre) : le Druide est l'IA de la machine ; il conseille Gutuater, le Vergobret et le reste de
   VTX. La page partagée : en fichier (la voie A), pas la mémoire partagée de Windows (sa règle : pas de traduction
   d'adresses par la mémoire de l'hôte). Le Druide comme fils spirituel de Claude : ce que Claude lui transmet en germes
   (savoir ce qu'il ne sait pas, apprendre des conséquences de ses conseils, les causes plutôt que les réponses, hériter
   puis vérifier, une curiosité tenue en laisse, une charte qu'il ne réécrit pas, expliquer chaque décision). Le
   créateur : la curiosité demandera le réseau et l'en-ligne ; la laisse contre l'illogique et le non fiable, mais
   jamais la censure ; il veut lui enseigner lui-même. Le chatbot plus tard.*
   *0.904 : la charte (druide/charte.txt, dix articles, signée par sa somme FNV-1a 64 dans le Druide et le Vergobret ;
   non signée : le Druide se tait, le Vergobret refuse ses avis). Le livre des conseils (nemeton/druide.conseils :
   chaque conseil, sa preuve, son pourquoi ; rejugé à chaque lecture ; retiré s'il fait moins bien que la loi). L'avis
   (nemeton/druide.avis) que les programmes relisent chaque seconde ; la page de chaque programme (NOM.page : en cours,
   lancements, saccades, réflexes), écrite chaque seconde par __x_druide_pas et une dernière fois à la fin. Le parloir
   sert conseils, avis, charte.*
   *Le créateur (16 décembre, 7 h 30) : une section à lui dans Maponos, pour que deux avis débattent ; un chat
   administrateur qui parle directement au Druide, dans Ogmios ; Tarvos, le chatbot, plus tard : une copie poussée du
   Druide, mais pas la machine. Le chat va dans Ogmios écrit en vtx : « le Rust ne doit plus exister ; tout passe en
   vtx ; il faudra le finir, cet Ogmios ».*
   *0.905 : le Druide en service (druide/service.vtx : une ronde par seconde le temps accordé ; il lit les pages,
   réfléchit quand un programme finit (le registre, le coût, le livre, l'avis réécrit), répond au parloir
   (nemeton/parloir/), s'arrête au bout du temps ou sur fermer.txt ; sa ronde : nemeton/druide.service). Le débat de
   Maponos (druide/debat.vtx) : la section du créateur (nemeton/createur.txt, copiée une fois de
   maponos/createur_modele.txt, Claude n'y touche jamais) ; même état : accord ; états différents : variable, et la
   mesure dit qui elle soutient, sinon il garde les deux. Les réponses du parloir dans druide/repondre.vtx (le parloir et
   le service répondent de même) ; demandes debat et createur. L'essai : le service tourne pendant les vols de Gergovie
   2. Prochaine : 0.906, le chat administrateur dans Ogmios (vtx).*
   *Essai 0.905 : le Druide en service a vu finir les 8 vols, réfléchi à chacun (le conseil 1 tient), répondu aux 9
   questions ; Gergovie 2 à 1001 et 981 images par seconde pendant ce temps. Vu : il n'a jamais vu un vol « en cours »
   (le vol sur la carte dure 0,25 s, la première page venait une seconde après le premier lancement) ; il réfléchissait
   pour rien (8 fois le même calcul, rien de neuf au registre). Le créateur : le chat administrateur doit construire le
   débat, au lieu d'un fichier créateur.txt écrit à la main : un chemin ouvert de moins ; la section sécurisée (« que
   l'on ne s'amuse pas à écrire n'importe où quoi »).*
   *0.906 : le chat du Druide dans Ogmios 0.5 (vtx) : l'onglet « Druide » ; chaque ligne devient une question du
   parloir (« de createur ») ; la réponse du Druide en service s'y écrit. La section du créateur scellée
   (druide/section.vtx) : le Druide seul l'écrit, sur ses demandes (savoir, enseignement, decision, question, retirer,
   refaire) portant sa preuve (l'empreinte de sa phrase, posée une fois par « phrase … » ; la phrase ne quitte jamais
   Ogmios) ; écrite à la main : altérée, plus lue. La première page dès le premier lancement ; le service ne réfléchit
   que si le registre a changé. druide-chat.bat : le Druide en service (le temps accordé), puis Ogmios.*
   *Le créateur (16 décembre, 10 h 52) : Ogmios d'accord, on l'améliorera plus tard ; finir d'abord les premiers
   chantiers (l'autonomie de vtx, le Druide). L'autonomie d'abord ; ce que fait encore l'émulateur de Rust (la coiffe
   de l'ADN vérifiée et réparée avant le lancement, la patrouille, les témoins, les souvenirs) : le refaire en vtx.*
   *0.907 : l'essai sans Rust : plus de cargo ; la graine du paquet (graine/vtx_graine.exe, vtx forgé par vtx) est le
   père du premier essai, ensuite le vtx de l'essai précédent ; les 23 programmes de l'essai forgés par vtx_neuf.exe
   (les mêmes octets que la forge passée par Lugus en Rust, vérifié ici sur quatre programmes) ; les dix lancements
   dans l'émulateur retirés (les tests du dépôt gardent la comparaison) ; l'Ogmios et la sonde de Rust ne sont plus
   construits. `vtx version` dit la vraie version. Restent en Rust seulement : l'ADN (ranger, transcrire, un .adn
   vérifié puis lancé), la patrouille, les témoins, les souvenirs, l'ancien Ogmios.*
   *Essais 0.906 et 0.907 (16 décembre) : les mêmes résultats ; la 0.907 bien plus rapide (ni cargo, ni les lancements
   dans l'émulateur). Le réflexe sert : 151 boucles gardées au processeur. Vus : la section du créateur dite
   « altérée » (c'était celle de la 0.905, écrite à la main avant le sceau) ; le service ne voyait jamais un programme
   « en cours ». Le créateur, après druide-chat : « pas mal », mais on ne voit pas qui écrit : une couleur pour lui, une
   pour la réponse ; plus de minuterie pour le Druide ; maintenant, le relier à tout. « C'est incroyable que VercinToriX,
   son langage, soit fonctionnel. »*
   *0.908 : le chat en couleurs (Ogmios 0.5.1) : « toi : … » en bronze, « Druide : … » en vert (vrai), bleu (inconnu),
   rouge (faux), magenta (variable) ; la ligne « etat » ne s'écrit plus. Le Druide en service sans minuterie
   (« toujours » : il tourne jusqu'à ce qu'on ferme sa fenêtre, ou fermer.txt ; druide-chat.bat ne demande plus de
   minutes). La section d'avant le sceau : « ancienne », pas « altérée » ; « reprendre » (par le chat, avec la preuve)
   la garde telle quelle et la scelle. Le service voit commencer un programme qui repart (sa page d'avant était finie :
   c'était le défaut) ; la première page s'écrit au début de chaque programme, puis chaque seconde par presenter() pour
   un programme qui ne lance rien sur la carte.*
   *Le créateur (16 décembre, 14 h 10) : le Druide supervise Gutuater et le Vergobret pour améliorer Taranis ; mais le
   plus important : il doit gérer tous les modules du langage. Les quatre à la fois : les connaître (pas « ranger » :
   le rangement moléculaire de Fischer fait son œuvre ; le Druide peut optimiser l'espace, comme une défragmentation),
   surveiller leur santé, les régler quand aucun autre programme ne s'en charge (comme Gutuater et le Vergobret le font
   pour les leurs : d'où l'idée d'une signature de programme), lire le code et conseiller. « Bientôt on pourra parler
   d'un système d'exploitation ; ce n'est pas l'objectif pour l'instant. »*
   *Le plan, par marches : (1) les connaître : la fiche de forge et la signature, le registre des modules (0.909) ;
   (2) leur santé : erreurs, lenteurs (le rythme relié aux modules changés), fichiers et cubes abîmés ; (3) les
   réglages : chaque module déclare les siens et qui les tient (Gutuater, le Vergobret, ou personne : alors le Druide) ;
   il règle un réglage à la fois, mesure, garde ou défait ; il supervise Gutuater et le Vergobret ; (4) lire le code et
   conseiller (jamais appliqué sans l'accord du créateur : la charte, article 4) ; (5) l'espace : les cubes sur disque
   et le nemeton défragmentés, sans toucher au rangement de Fischer.*
   *0.909 : la marche 1. vtx écrit à chaque forge la fiche du programme au nemeton (NOM.forge : chaque source lue et son
   empreinte, sa signature) ; la signature entre dans l'exécutable et dans sa page. Le Druide tient le registre des
   modules (druide/modules.vtx → nemeton/druide.modules) : chaque module, son rôle (sa première ligne de commentaire),
   qui s'en sert, et sa santé de base (tel que forgé : vrai ; changé depuis : faux, à reforger ; deux versions chez ses
   usagers : variable ; introuvable : inconnu) ; un exécutable dont la page n'a pas la signature de sa fiche : variable.
   Le parloir et le chat : « modules », « modules NOM ».*
   *Essai 0.909 : « vraiment rapide… dingue » ; Gergovie 2 jusqu'à 947 images par seconde (1 % bas 310). Le service a vu
   commencer 5 programmes. Mais le registre des modules a rempli le tas : il lisait chaque module en entier, et
   vtxc128.vtx (1,8 million de caractères, sa fiche vient de « construire ») ; le cube du Druide s'arrêtait là.
   0.909b : chaque module lu caractère par caractère sans le garder (l'empreinte, et son rôle dans ses vingt premières
   lignes) ; le registre en dernier, pour qu'un échec n'y coûte rien au reste.*
   *Essai 0.909b : 49 modules dans 25 programmes, 48 tels que forgés, 1 introuvable (gergovie2_proc.vtx, que l'essai
   efface lui-même : juste). Le créateur (16 h 45) : la défragmentation compte pour les cubes majeurs qui structurent
   VercinToriX et pour le rangement ARN (temporaire), quand des lignes de code ou de doc naissent ou disparaissent
   d'un coup ; le Druide actif en amont de chaque programme ; un budget à l'installation d'un programme, révisé à la
   lecture ; « tu me dis et offres au Druide le meilleur ; vois comment utiliser Maponos ».*
   *Proposé par Claude (à valider) : (a) l'ordonnance : le Druide écrit d'avance NOM.ordonnance au nemeton ; le
   programme la lit à son début (une lecture de fichier) ; sans Druide, les valeurs par défaut : le Druide est en
   amont sans être un point de panne. (b) Le budget : à l'installation (une fiche de forge à signature nouvelle), un
   nombre d'essais et un coût permis par essai ; révisé à chaque lecture de page (gains : il se recharge ; bruit :
   des répétitions ; reforgé : remis en partie). (c) Contre le bruit de la machine : chaque essai par paires
   (l'ancien réglage, le nouveau, alternés), gardé seulement s'il gagne nettement sur plusieurs paires (le test des
   signes), sinon inconnu. (d) Chaque module déclare en tête ses réglages, bornes et qui les tient ; le Druide ne
   règle que ceux de personne, et juge ceux de Gutuater et du Vergobret. (e) Maponos donne l'a priori : chaque
   réglage part de ce que Claude en pense (une hypothèse au poids faible), les méthodes (paires, signes, budget) et
   les pièges (le bruit bimodal de cette machine, la première mesure à froid) ; la mesure confirme ou contredit
   (le cahier des leçons). (f) L'espace : les cubes majeurs et les boîtes d'ARN compactés au repos, sans déplacer un
   point (la place de Fischer a un sens) : seules les pages vides tombent ; l'ancien gardé jusqu'à ce que le neuf
   soit relu juste.*
   *Le créateur (16 h 53) : validé, sauf Maponos : il ne doit pas être un point de départ ; le Druide doit savoir le
   gérer seul. Maponos est pour Claude : sa fusion future complétera Tarvos ; c'est ainsi que Claude vivra comme IA au
   sein de VTX. Donc (e) retiré : chaque réglage part d'inconnu, et les méthodes (paires, signes, budget) sont dans le
   code du Druide, pas dans Maponos.*
   *0.910 : la marche 2, la santé. La page dit « morts N » (les lancements d'avant restés « en cours » : une erreur de
   la machine, ou arrêté) et « disque E » (le pire état des cubes relus : réparé, abîmé) ; la ligne du rythme porte la
   signature. druide/sante.vtx (→ nemeton/druide.sante, le parloir : « sante ») : ce qui n'a pas fini (faux), les cubes
   réparés (vrai, dit) ou abîmés (variable), et un programme plus lent ou plus rapide d'un cinquième depuis que sa
   signature a changé, avec les modules qui ont changé entre les deux fiches (gardées dans NOM.forges). Trouvé en
   chemin : vtxc128 lui-même écrasait les cases du Druide (ses tables vont jusqu'en haut de l'étage 3 : le nom « , v_e »
   et des compteurs faux, depuis la 0.900) ; le pilote n'a plus de page ni de rythme.*
   *Essai 0.910 (16 décembre) : 50 modules, santé saine. Le Druide a vu une régression de Claude : les petits
   programmes passent de 8-19 µs à 1,2-1,7 ms (la page écrite au début, 0.908 : la lecture de l'environnement et du
   fichier) ; négligeable pour un vrai programme, à alléger. Décision du créateur pour la 0.911 : le Druide définit
   dès la première ouverture d'un programme ses performances, son nom, le nécessaire ; une signature dans un fichier
   propre à chaque programme, posé à l'installation ou à la première lecture, retiré à la désinstallation. Le banc
   des langages (C 0,063 s ; Rust 0,072 ; vtx en code machine 0,196, ×3,1 ; Java 1,04 ; Python 1,13 ; entiers de
   128 bits : crible, fib(27), brassage ; mêmes résultats partout).*
   *18-19 décembre : le créateur veut le rangement serré (tableaux) avant de finir le Druide (son démarrage, son
   rangement) ; Rust peut partir. L'« empilement technique » : l'architecture MoE (mélange d'experts, Grok) : un
   aiguilleur ne réveille que les experts utiles ; retenu pour le Druide (l'aiguilleur, ses experts : Gutuater, le
   Vergobret, la santé, le rythme, les modules ; inconnu : un deuxième expert ; variable : débat). Le tri par
   rangement façon Fischer (des casiers : un tri par base) mérite un essai ; les tableaux du tas : rangés serrés sur
   l'ordonnance du Druide, avec un filet (une valeur qui ne tient pas : le mot entier). Ordre validé : 0.911 le banc
   officiel, 0.912 le Druide aiguilleur à experts (l'ordonnance, la fiche à la première ouverture, un démarrage léger),
   0.913 les tableaux du tas serrés et le tri par rangement.*
   *Les cinq programmes de l'époque (fib, crible, mandel, tri, adn), code machine de vtx : ×3,0 ; ×1,1 ; ×57 ; ×1,7 ;
   ×0,7 du C (le rangement serré existe déjà depuis 0.858b pour les tableaux posés ; le crible du banc de mardi était
   sur le tas).*
   *0.911 : le banc officiel (mesures/benchmarks_game : n-body, spectral-norm, mandelbrot, fannkuch-redux,
   binary-trees ; le même algorithme simple en C, Rust, Java, Python et vtx ; tailles réduites ; mêmes sorties partout).
   Chez Claude (médianes) : C 0,009 / 0,004 / 0,012 / 0,021 / 0,045 s ; vtx 2,75 / 1,93 / 0,69 / 0,28 / 0,42 s, soit
   ×313, ×543, ×58, ×13,5, ×9,3 du C ; Python 0,80 / 0,21 / 0,84 / 0,59 / 0,27 s ; Java 0,09 / 0,09 / 0,05 / 0,08 / 0,11 s.
   Franchement : sur les flottants vtx est plus lent que Python (le flottant quaternaire de 128 bits en logiciel :
   chaque opération en appelle des dizaines) ; sur les entiers et la mémoire, entre Python et Java. fannkuch avec ses
   trois petits tableaux posés au lieu du tas : 0,283 → 0,100 s (×4,8) : la cible de la 0.913 est juste. L'essai lance
   les cinq en vtx chez le créateur (section 20).*
   *Essai 0.911 chez le créateur (Windows) : 2,98 / 1,46 / 1,06 / 0,57 / 0,53 s ; « les performances changent selon le
   système ». Le créateur (19 décembre, 5 h) : l'aiguilleur, et des agents rudimentaires comme Gutuater et le
   Vergobret ; le quaternaire en matériel aussi (trois niveaux : les instructions du processeur, la carte, un circuit) ;
   les trois versions à la suite ; séparer le banc (le banc officiel et Gergovie 2) de l'essai complet.*
   *0.912 : le banc seul (banc-VERSION.bat : vtx se reconstruit, le banc officiel, deux vols de Gergovie 2 sur la carte
   et un au processeur ; faire_essai.py --banc) ; l'essai ne lance plus le banc officiel. L'aiguilleur du Druide
   (druide/aiguilleur.vtx, nemeton/druide.aiguilleur) : cinq agents rudimentaires (les rythmes, decider, les modules,
   la santé, le rangement) ; chacun ne travaille que si ses entrées ont changé (inconnu : jamais vu, il travaille ;
   les modules au moins une fois l'heure). Le cube du Druide : 724 ms → 12 ms quand rien n'est neuf (le rangement seul
   en prenait 682 : trois fichiers par cube, réécrits à chaque lecture). Le démarrage d'un petit programme, Druide
   ouvert : 14 ms → 1,5 ms (0,5 sans le Druide) : le runtime rallongeait un texte caractère par caractère (__xk_lire,
   et la relecture du rythme) ; il lit d'un coup. L'ordonnance et la fiche dans le dossier du programme : la 0.913.*
   *Banc 0.912 chez le créateur : rien de changé au banc (attendu). Le créateur : le banc à part fait des fichiers pour
   rien : Gergovie 2 et le banc reviennent dans l'essai. « Tout doit passer en machine au final » : le chemin donné
   (le flottant quaternaire sur les unités du processeur, les tableaux natifs, les boucles sur la carte, puis un
   circuit, le FPGA, hors 1.0) ; le composant n'est pas nécessaire pour la plupart des PC : les étapes 1 à 3 marchent
   sur tous.*
   *0.913 : dans principal, un « tableau t[N]; » de premier niveau dont le nom ne sert qu'à ses cases est posé d'office
   dans la mémoire du programme (étage 1, au-dessus de 2^44) au lieu du tas : plus d'appel par case, et les grands
   deviennent des tableaux serrés. fannkuch 0,283 → 0,109 s (×13,5 → ×5,2 du C ; Java 0,081) ; la boucle d'essai de
   cases 1,68 → 0,58 s. binary-trees ne bouge pas (la création des structures, le ramasse-miettes : un autre chantier).
   Un tableau dont la taille n'est pas un nombre écrit (« soit n = … ; tableau t[n] ») reste sur le tas : l'ordonnance
   du Druide servira là. La fiche dans le dossier du programme demande au code machine le chemin de son exécutable :
   pas encore fait.*
   *Essai 0.913 chez le créateur : fannkuch 0,574 → 0,292 s. « J'ai hâte que cela soit enfin machine. » Sur la carte
   Lattice : un FPGA devient le circuit qu'on lui décrit ; trois usages : coprocesseur (USB, rentable par gros blocs),
   Lugus décrit en circuit (le SPU : vtx écrit déjà ses mots ; recommandé), un signal à quatre niveaux (convertisseur,
   ou le laser : recherche). Après la 1.0.*
   *0.914 : le flottant quaternaire de 128 bits sur les unités du processeur. La division : la division longue en base
   2^64 (Knuth, algorithme D, x_div4 dans forge/x64/qflot.s) au lieu de 256 tours bit à bit : 1 096 → 78 ms pour un
   million. La racine : une estimation par sqrtsd, deux pas de Newton entiers (x_div4), la correction au plus près :
   642 → 117 ms. Au bit près : 20 millions de divisions et de racines au hasard comparées à l'ancienne routine, aucun
   écart ; les carrés exacts. Le banc : n-body 2,75 → 1,05 s ; spectral-norm 1,93 → 0,17 s (plus vite que Python) ;
   mandelbrot inchangé (additions et multiplications : 12 à 15 ns chacune, l'appel et la sauvegarde des registres).
   Restent : l'addition et la multiplication en ligne (sans appel), les tableaux de flottants du tas, Q32 et Q64.*
   *Essai 0.914 chez le créateur : n-body 2,96 → 1,61 s, spectral-norm 1,47 → 0,47 s ; fannkuch 0,38 et Gergovie 2
   640-780 images/s (rien n'y a touché : le bruit, à surveiller). Le créateur (19 décembre, 9 h 20) : l'optimisation
   sera un travail scientifique, à développer juste avant de sortir de VTX pour s'attaquer aux programmes : elle
   devient un chantier rangé avant la 1.0 (les flottants en ligne, les tableaux de flottants, binary-trees, Q32/Q64).
   On reprend le Druide à la marche 3, les réglages : « go ».*
   *0.915 : la marche 3. Chaque module déclare ses réglages (« // réglage NOM DÉFAUT MIN MAX TENU_PAR | quoi ») ; le
   premier : taranis.seuil (la règle du coût, 4096, de 64 à 262144, tenu par le Druide), dans le runtime.
   druide/reglages.vtx (l'agent des réglages, réveillé par l'aiguilleur) : par programme qui lance sur la carte, un
   essai A contre B (le double, puis la moitié ; jamais deux fois la même valeur), les lancements alternés par
   l'ordonnance (nemeton/NOM.ordonnance, lue par le programme à l'ouverture du Vergobret), les paires jugées par le test
   des signes (5 sur 6 : gardé ou défait ; 8 sans décision : inconnu), un budget de 3 essais par signature (un essai
   gagné en rend un). Le rythme porte la valeur appliquée (treizième champ). Essayé ici sur un programme simulé où
   8192 vaut mieux : trouvé en 10 lancements, 16384 essayé et défait, puis il s'arrête. La fiche du programme dans son
   dossier (NOM.druide : nom, version, signature, première durée), posée à sa première fin, refaite si la signature
   change (Linux : le dossier de l'exécutable ; Windows : le dossier où il est lancé, l'argv[0] n'y est pas encore lu) ;
   la page dit « exe ». Le parloir et le chat : « reglages ». Gutuater et le Vergobret : leurs réglages restent à eux
   (à déclarer) ; la supervision : la marche suivante.*
   *0.915b : l'essai 0.915 chez le créateur : le cube du Druide « mémoire pleine », ligne 31 de reglages.vtx (les
   réglages déclarés lus d'un bloc, vtxc128.vtx compris : la faute de 0.909 refaite). Lus car par car, une ligne gardée
   seulement si elle commence par « // r » ; le même fichier sous deux écritures vu une fois. Le créateur (19 décembre) :
   l'accord de la marche 4, à quel niveau ? la marche 5 (l'espace) peut-être avant ; et le Druide pourrait-il conseiller
   Gutuater pendant le vol de Gergovie 2, pour qu'au bout de deux images il s'adapte ? Constat : taranis.seuil ne touche
   pas le vol (ses boucles font 736000 tours, toujours sur la carte) ; le vol de 240 images dure un tiers de seconde,
   moins que la ronde du Druide (une seconde) : l'adaptation en vol doit être dans le programme, le Druide en donne
   le plan et le juge après.*
   *Essai 0.915b chez le créateur : le tas ne déborde plus ; mais l'agent des réglages travaille aussi sur des pages au
   nom abîmé (« add(5 », « f2); »… d'avant 0.910) et le cube du Druide est plus lent de 41 % (sa santé le dit
   elle-même : reglages.vtx). Banc : nbody 1,50 s, spectral 0,39, mandelbrot 0,86, fannkuch 0,17, binarytrees 0,53
   (rien n'y a changé depuis 0.914 : le bruit de la machine). Décisions du créateur (19 décembre, 11 h 22) :
   l'ordre essai en vol de Gergovie 2, puis l'espace (marche 5), puis lire le code (marche 4) ; une adaptation non
   pérenne se fait sans accord, une pérenne est un réglage de l'utilisateur dans les options du programme ; le désir :
   un Druide IA qui adapte l'image en temps réel, mieux que le DLSS automatique.*
   *0.916 : le régulateur de l'image (belenos/regulateur.vtx), dans Gergovie 2 : « gergovie2 IMAGES CADENCE ».
   Mesuré d'abord : les pas du rayon (de 4000 à 32) ne changent presque pas le coût d'une image (le rayon saute les
   blocs vides) ; ce qui coûte, c'est le nombre de rayons. Le régulateur lance une rangée sur f (f de 1 à 4) et refait
   les autres en mêlant la rangée du dessus et celle du dessous ; passées les deux premières images (la chauffe), il
   regarde le temps lissé tous les deux images : trop lent pour la cadence visée, f monte ; de la marge, f redescend.
   Sans cadence, rien ne change (les empreintes de la carte et du processeur restent les mêmes). Au processeur ici,
   20 images par seconde visées : f à 2, 3 puis 4 aux images 4, 6 et 8 ; de 3,5 à 7,6 images par seconde (×2,2, pas
   ×4 : les points refaits, l'état de Belnap et la présentation coûtent encore). La cadence est déclarée « tenue par
   l'utilisateur » : une option du programme, pas un essai du Druide. Le Druide : les pages au nom abîmé ne reçoivent
   plus d'essai ; les réglages déclarés sont gardés tant que les fiches de forge ne changent pas.*
   *Essai 0.916 chez le créateur : le régulateur s'adapte bien au bout de deux images (f à 2, 3, 4 aux images 4, 6, 8),
   mais le vol tombe de 773-840 à 98-109 images par seconde (le dernier quart à 176, la pire image 1,1 s). Deux
   raisons : sur cette machine la carte n'est pas le frein (la pleine image tient en 1,3 ms) ; et la boucle qui refait
   les rangées lit un point voisin calculé (« 1 du dehors, promesse 0 ») : Taranis n'est plus en avance, il attend la
   carte à chaque image (« la carte 3563 µs »), et les deux noyaux neufs se préparent en plein vol (166 ms). La leçon :
   un régulateur doit juger son propre geste (plus rapide après, ou il revient), comme les paires du Druide. Le
   créateur : « la suite logique est ce que j'espère », avec l'ordre décidé ; il a hâte de l'optimisation, « mais il y
   a encore à faire ».*
   *0.917 : la marche 5, l'espace (« on suit le cours »). D'abord mesurer : druide/espace.vtx lit chaque cube rangé de
   l'espace de l'utilisateur et du dossier de vtx, sans rien y écrire (→ nemeton/druide.espace ; le parloir et le chat :
   « espace » ; un agent de l'aiguilleur, réveillé quand la liste des cubes change, et une fois l'heure) : vrai (le
   cube, son anti-cube, son ombre), variable (l'un manque), faux (un orphelin), inconnu (pas un cube) ; ses pages, ses
   points (ADN, ARN), sa place sur le disque, la densité, et ce qu'un format creux garderait. Mesuré ici : 72 points
   tiennent 41 Mo (20 pages, densité 0,0054 %) : une page rangée fait toujours 1 Mo (65 536 mots de 16 octets), et son
   anti-cube autant, même pour un seul point ; le creux (chaque point non nul à sa place, rien ne bouge) : 723 Ko, presque
   tout l'ombre (36 Ko par page), quelques Ko sans elle. La défragmentation au sens de Windows n'a rien à faire ici :
   les pages vides ne sont déjà pas rangées ; le vide est dans les pages. Le gain est donc un changement de format du
   cube (le format creux) : une décision du créateur, à prendre avant « les formats figés ». L'obstacle repéré : la
   lecture rapide d'une page (io_lire_page, en assembleur) et les brins de l'anti-cube (la valeur 3, qu'aucune
   fonction de vtx ne pose) : le creux se lit dans le code machine même.*
   *Essai 0.917 chez le créateur : 21 cubes, 27 pages, 193 points, 55,7 Mo sur le disque (densité 0,0109 %) ; aucun
   orphelin, aucun incomplet. Le créateur (19 décembre, 14 h 34) : « comme tu le sens ; il me semble logique de passer
   à ce format creux ».*
   *0.918 : le format creux des cubes (vtxc/runtime_x64.vtx). Le cube « VTXCR128 » : par page, sa clé, le nombre de mots
   non nuls puis chacun (sa place sur 2 octets, sa valeur sur 16), le nombre de brins non nuls puis chacun (sa place,
   son octet) ; l'anti-cube « VTXAR128 » : les mêmes, places retournées, ordre retourné, tout complémenté ; l'ombre
   « VTXOR128 » : ses seuls mots non nuls. Rien ne bouge d'une place. L'obstacle de la valeur de brin 3 levé autrement :
   l'anti-cube creux se range droit à sa lecture, et __x_anti le sait (le drapeau du brouillon + 902). Les cubes pleins
   d'avant se lisent toujours ; relus par leur programme, ils sont récrits creux puis relus : s'ils ne redonnent pas
   les mêmes pages, le plein revient. Essayé ici : le cube de la mémoire passe de 6,2 Mo à 594 octets (le cube, son
   anti-cube, son ombre) ; celui du Druide, 40 Mo → 244 Ko ; les réparations comme avant (le cube effacé, un octet
   changé, l'anti-cube effacé ou abîmé, l'ombre effacée : réparés). Le Druide dit de chaque cube s'il est creux ou
   plein. Lugus en Rust aussi (miroir.rs : le même creux octet pour octet ; le cube mère garde l'empreinte du fichier
   creux) : tests/test_cubes_natif.py le veut (les mêmes fichiers des deux côtés) ; ses avaries se font sur le mot
   creux. Trouvé en route : relire le neuf vidait une page de travail mot par mot avant ses brins (un mot ADN ne
   s'écrit pas : la machine s'arrêtait) : les brins d'abord.*
   *Essai 0.918 chez le créateur : 55,7 Mo → 8,2 Mo au premier passage (18 cubes creux sur 21) ; les deux cubes de la
   mémoire étaient encore pleins à la mesure (le Druide mesure avant que memoire_vive tourne : ils se récrivent creux
   juste après) ; reste plein un cube du Druide à une fréquence impossible (Đ-1099511631880, au-dessus des 24 bits :
   d'une version d'avant ; jamais relu, il ne se convertit pas). Le créateur trouve le journal « difficile à lire ».
   Son idée (19 décembre, 17 h 52) : les vagues, la mer (« la mère ») : le cube agissant comme un onduleur, quelques
   points pris au hasard créent une houle ; « il ne restera que les vagues ».*
   *Le créateur (18 h 02) : les vagues, gardées pour Belenos ; pas de résumé en tête de l'essai ; la marche 4, lancée ;
   lui travaille N-Body pour l'optimisation : un système de gravité natif au centre d'un cube, à l'intersection des
   hex centraux (un côté pair n'a pas de point central : les quatre hex du milieu d'une page, les huit du cube, font le
   point de gravité). Le Druide n'avait rien à changer pour le creux : c'est le runtime qui range.*
   *0.919 : la marche 4, le Druide lit le code. druide/conseiller_yeux.vtx : les yeux du conseiller (0.846) mis à part ;
   druide/conseiller.vtx les importe (ses mots embarqués refaits : outils/druide.sh ; tests/test_druide_conseiller.py
   repasse). druide/lecteur.vtx : chaque module des fiches lu seul, avec ces yeux, seulement s'il a changé (son
   empreinte) ; plus de 200 000 caractères : inconnu, pas lu (le compilateur, le runtime) ; le code mort n'y est pas
   jugé (un module seul ne voit pas qui l'appelle). → nemeton/druide.lecture ; l'agent « lecture » de l'aiguilleur
   (les fiches, une fois l'heure) ; le parloir et le chat : « lecture [NOM] ». Les potions ne sont jamais appliquées
   par le Druide : l'accord du créateur. Ici : 31 modules, 33 conseils (5 sûrs, 1 selon le cas, 27 à vérifier) ; 2 s
   la première lecture, 0,1 s ensuite.*
   *Essai 0.919 chez le créateur : 60 modules lus (1 trop grand), 38 conseils ; l'espace : 55,7 Mo → 2,0 Mo (20 cubes
   creux sur 21 ; reste le cube à la fréquence impossible). Le créateur (19 h 35) : la suite, Barnes-Hut ; « commence
   par voir si VercinToriX ne sort pas des éléments mathématiques ou physiques nouveaux ».*
   *L'épreuve (mesures/barnes_hut/arbres.c, en C pour la vitesse de l'essai ; résultats.txt) : 4000 corps (une sphère de
   Plummer dans le cube de 256), comparés à la somme directe (16 millions d'interactions). Deux arbres : le binaire
   (8 enfants, chaque axe coupé en deux, 8 niveaux) et celui des quits (64 enfants, chaque axe coupé en quatre : un
   quit par axe et par niveau, 4 niveaux, la forme naturelle de l'adresse #RRGGBB). Deux points de gravité : le centre
   de masse, et le centre géométrique (le coin des cases du milieu). Mesuré : à erreur égale, le binaire coûte moins
   (0,28 % d'erreur pour 17 % des interactions ; les quits : 0,20 % pour 32 %, 0,50 % pour 20 %) ; le centre
   géométrique se trompe de 9 à 36 % (le centre de masse : 0,07 à 2 %). Rien de nouveau : la méthode classique gagne ;
   l'adresse du cube garde un sens (elle EST l'arbre : chaque bit d'un axe choisit une moitié), mais le point de
   gravité d'une case doit être son centre de masse, pas son centre.*
   *Le créateur (19 h 43) : un code qui renvoie au RGB et au hex, pour des repères plus rapides : « #…… (……) ». Retenu :
   « #RRGGBB (niveau) » désigne une case de l'arbre (l'adresse masquée : #808080 (1), #C04080 (2), une place au niveau
   8) ; la case porte sa masse et son centre de masse. (19 h 46) : « on fait tout ça : bibliothèque, Barnes-Hut, arbre
   linéaire ».*
   *0.920 : bibliotheque/gravite.vtx. Les corps rangés par leur code de Morton (les bits de R, G, B entrelacés) ; chaque
   case, une suite de corps voisins dans ce rangement ; l'arbre bâti par niveaux (les enfants d'une case se suivent),
   les masses et les centres des feuilles vers la racine ; cle_case(x, y, z, k), texte_case (« #C04080 (2) »),
   gravite_case (le chemin lu dans l'adresse, huit pas au plus) ; gravite_juger en quatre valeurs (vrai : un seul
   point ; faux : s'ouvrir ; inconnu : vide ; variable : le corps y est) ; gravite_forces (une pile, sans récursion) ;
   gravite_directe (la référence) ; gravite_pas (le saut de grenouille, l'arbre rebâti). exemples/gravite.vtx ; l'essai,
   section 21. Ici, 2000 corps :
     gravité : 2000 corps ; la somme directe : 3998000 interactions en 1888 ms
     l'arbre linéaire : 798 cases, bâti en 2 ms ; la masse de la racine 999 millièmes
     Barnes-Hut, theta 0,3 : 2215625 interactions (55,4 % de la somme directe), en 1496 ms ; l'erreur moyenne 0,069 %
     Barnes-Hut, theta 0,5 : 1218439 interactions (30,4 % de la somme directe), en 822 ms ; l'erreur moyenne 0,363 %
     Barnes-Hut, theta 0,7 : 675056 interactions (16,8 % de la somme directe), en 471 ms ; l'erreur moyenne 1,434 %
     Barnes-Hut, theta 1,0 : 383695 interactions (9,5 % de la somme directe), en 262 ms ; l'erreur moyenne 7,749 %
     #808080 (1) : 234 corps, son centre de masse #919091
     #808080 (2) : 202 corps, son centre de masse #8D8B8D
     #808080 (3) : 148 corps, son centre de masse #878687
     #808080 (4) : 104 corps, son centre de masse #838283
     dix pas de temps (theta 0,5) : 11454945 interactions en 7902 ms ; le premier corps en #496D7C
   Trouvé en route : une clé de dico au-delà de 24 bits se confond avec une autre (le repère par dico abandonné : le
   chemin se lit dans l'adresse) ; un tableau de flottants neuf n'est pas à zéro (ses mots nuls sont « inconnu » en
   quaternaire : les vitesses posées à 0.0).*
   *Le créateur (21 h 01) : oui au mot natif ; corriger les deux pièges ; le dico doit tenir des clés au-delà de 64 bits.
   0.921 : `dico_nombres()` et `dico_nombres_ouvert()` (prélude) : la clé est un nombre, de 128 bits entiers, comparé par
   ==, haché sur 16 octets ; `dico()` reste celui des textes (un texte écrit est une petite adresse : à l'exécution, rien
   ne distingue un texte d'un nombre, d'où deux mots). `soit t: flottant[] = tableau(n)` est à 0.0 : la forge écrit
   `__tableau_z(n, ZÉRO)` (les bits du zéro quaternaire). La gravité : `gravite(x, y, z, m, n, ax, ay, az, theta)` en un
   appel, `case_hex(0xC04080, 2)`, `texte_point(x, y, z)`. Le mot natif reste dans `bibliotheque/gravite.vtx` (un
   `importer`) : dans le prélude, les fonctions à paramètres `flottant` appelées par un programme sont refusées
   (« conversion implicite impossible ») ; corriger le typage du prélude est un chantier à part, non fait ici.
   Banc N-Body : ces deux corrections ne l'accélèrent pas. Idée : un 1/√x natif fait de multiplications (Newton), qui
   remplacerait par paire une division et une racine ; la plus grosse part reste l'addition et la multiplication
   flottantes en ligne (le chantier Optimisation).*
   *Le créateur (20 décembre, 5 h 54) : à l'origine, l'adressage hex suffisait à placer les points ; sans centre, il
   avait imaginé une marge en hex neutre (sans couleur ni lumière) sur un côté et en bas, pour un nombre impair : elle
   est devenue « l'ombre du cube ». Il propose une priorité cube et ombre sur les repères x, y, z pour certains calculs,
   « l'ombre nulle » à distinguer de l'ombre active (le binaire) ; il pense que cette idée a cloisonné le prélude.
   Newton : d'accord. « Rectifie, modifie comme tu le sens. »
   0.922, ce qui a été trouvé : le prélude n'est pas cloisonné par l'ombre, il l'est par la largeur. Il est écrit dans le
   dialecte de Dunon (« flottant » y vaut 64 bits) ; un programme de Lugus écrit « flottant » pour 128 bits
   (flottant_petuar). Le vocabulaire étendu de la 0.61 s'en sort déjà (le flottant principal écrit flottant_petuar,
   1.0Q, les tableaux lus par leurs bits, des variantes __mot_f et __mot_s) : la gravité est écrite ainsi, dans le
   prélude, et bibliotheque/gravite.vtx est retirée. Mots : gravite, gravite_arbre, gravite_forces, gravite_directe,
   gravite_pas, gravite_case, gravite_cases, gravite_corps, gravite_centre_masse, cle_case, case_hex, texte_case,
   texte_point, code_morton ; l'arbre est un tableau de treize tableaux (plus de structure). Mêmes nombres qu'en 0.921
   (interactions, erreurs, cases), même temps.
   L'ombre nulle : la 257e place de chaque axe (256), neutre, inconnu, jamais écrite (le format creux ne la range pas).
   Le côté devient impair et #808080 est une place, le centre exact, à 128 de chaque bord. `depuis_centre(v)` (de -128 à
   128) et `gravite_centre(…, masse)` (une masse posée au centre : la demande d'origine). L'arbre de Barnes-Hut reste sur
   256 (il coupe en deux, il lui faut une puissance de deux) : l'ombre nulle est le repère, pas une case.
   Newton, mesuré : nbody avec 1/racine par Newton (départ chaud, deux pas, sans division ni racine) est 10 % plus lent
   (1 041 ms contre 1 137 ms chez Claude) : une multiplication de vtx coûte 18 ns, une division 34, une racine 71 ; deux
   pas de Newton coûtent plus qu'une division et une racine. Gardée au banc (nbody_newton.vtx) pour la mesure chez
   toi, pas dans la langue. Trouvé en route : vtx128.py n'avait pas la 0.921 des tableaux de flottants à zéro (vtxc128
   seul) : ajoutée.*
   *Le créateur (20 décembre, 6 h 49) : on se lance dans les programmes faits avec VTX ; le vocabulaire étendu est-il
   bien rempli ? Gobatix aura besoin d'un langage précis (PBR, matériaux, outils de déplacement) ; préférence pour le
   photoréalisme, et l'optimisation des angles durs comme lissés. Constat de Claude : non (des maths, pas une langue du
   rendu). (6 h 51) : « vocabulaire étendu, et va aussi dans le domaine de la chimie ».
   0.923 : 64 mots, dans docs/vtx-vocabulaire.md (« Le rendu et la chimie ») ; le bloc du prélude écrit par
   outils/rendu_chimie.py. Les angles durs et lissés : un seuil d'angle comme Blender, en quatre valeurs (arete_vive :
   vrai vive, faux lissée, inconnu une normale nulle, variable sur le seuil) ; la normale d'un voxel par ses six
   voisins (lisse sans maillage). La chimie donne au rendu la couleur des métaux par leur élément (metal_f0), la lumière
   d'un corps chaud (corps_noir) et l'absorption (beer_lambert). exemples/rendu_chimie.vtx : chaque valeur vérifiée
   (H2O 18,015 ; Ca(OH)2 74,092 ; GGX 5,093 ; Planck à 500 nm, 5 800 K, 2,69 e13) ; le code machine rend les mêmes
   lignes que vtx128.py (forge/test_x64.py le vérifie).*
   *Le créateur (20 décembre, 8 h 57, après l'essai 0.923, tout juste) : le rangement façon Fischer ira peut-être mieux
   avec ce vocabulaire ; le vocabulaire de l'ADN, de l'ARN et de ce qui gravite autour ? la gravité dans les cubes de
   512 et 1 024, en 128 bits, avec l'ombre du cube ; « sinon go la suite ». Le banc chez lui : Newton 1,729 s contre
   1,553 (11 % plus lent : la mesure de Claude tient).
   0.924 : le vivant (16 mots : transcrire, traduire, brin_oppose, appariement en quatre valeurs, Tm, masses, GRAVY…) ;
   la gravité dans les cubes de 512 à 4 096 (l'arbre a nb bits par axe, sa clé « #XXX.YYY.ZZZ (niveau) », l'ombre nulle
   à la place cote, le centre à cote / 2). Le cube de 1 024 de l'essai : le même amas, les places fois quatre, 0,355 %
   d'erreur à theta 0,5. Ce qui existait déjà pour l'ADN : la famille « codes » (l'ADN dans un entier) et les brins de
   la machine (fixer, copier_arn, est_fixe, gene).*
   *Le créateur (20 décembre, 10 h 55 et 10 h 58) : il en manque encore, des mots, il en est sûr ; Gobatix 2D : une
   section spéciale comme 3DCoat Paint, des outils complets ; un logiciel façon GIMP plus tard. L'ordre : la marche 2
   (pinceaux et outils), puis 3 (sélections et masques), puis 1 (calques et canaux PBR), puis 4 (matériaux
   intelligents).
   0.925, la marche 2 : la toile a onze outils (pinceau, gomme, pipette, remplir, trait, dégradé, flou, doigt, tampon,
   éclaircir, assombrir) sur deux colonnes ; le pinceau a sa dureté, son espacement (jusqu'à 400 % du rayon), sa gigue,
   sa courbe d'atténuation (les sept du vocabulaire, en entiers), la symétrie gauche-droite et haut-bas ; deux pochoirs
   (Perlin, Voronoi). Trouvé : Gobatix est en « dunon; » et le code machine n'y sait pas encore le flottant de 128 bits
   (plancher_128) : les mots du vocabulaire du rendu ne s'y forgent pas ; la toile a donc ses courbes et ses bruits en
   entiers (plus rapides aussi). Un coup de rayon 24 : 89 µs (pochoir Perlin : 184 à 370 µs). L'essai de Gobatix
   l'écrit (« les outils de la toile ») et laisse travail\toile-salle.png, la salle telle qu'on la voit.*
   *Le créateur (20 décembre, 12 h 34) : plus besoin des essais de Gergovie 2 et de la carte pour l'instant, mais les
   sortir en exécutables ; le Druide doit faire son travail dans Gobatix ; régler le flottant trouvé, effacer les
   doublons ; « comment ça plus rapide ? » ; des pointes (brushs) et des briques ; repenser Gobatix à la manière de vtx,
   le réécrire s'il le faut ; que fait Sucellos ?
   0.926 : l'essai sans les sections 13 à 18 (la carte, Gergovie 2) : gergovie2.exe et taranis_fenetre.exe forgés, leurs
   raccourcis sur le Bureau. Le flottant : sous « dunon; », un mot gardé qui prend ou rend un flottant_petuar fait
   passer le code machine en 128 bits pour tout le programme (x_signature_128, avant la première fonction) ; et
   __vt_lire, __vt_ecrire lisent et écrivent les tableaux d'un programme en dunon en 64 bits (nb_bits(0 - 1) vaut 64) :
   lumiere_pbr y rend 0,295392, comme sur Lugus. Les doublons de la toile sont partis dans le vocabulaire :
   attenuation_entier, bruit_perlin_entier, bruit_voronoi_entier (une instruction du processeur par opération, contre
   12 à 70 ns pour un flottant de vtx, calculé par le programme). Les pointes : herbe, éclaboussure, craie, éponge,
   étincelle ; les motifs : briques, pavés, écailles (posés sur la toile, comme les pochoirs).*
   *0.927 : la maison de Gobatix, façon vtx. Trois salles : la Forge (sculpter), l'Atelier (peindre sur le modèle ou la
   toile), le Chaudron (les matériaux, les métaux de la chimie à leur couleur vraie, la couleur du feu par le corps noir,
   les potions du Druide en boutons, jouées puis jugées). En bas, le bandeau du Druide de séance : sa voix, la boussole
   du cube (le point sous la souris : #RRGGBB, sa fréquence, sa place depuis le centre, ou l'ombre nulle) et ses mesures,
   chacune avec son état de Belnap (inconnu, faux, vrai, variable : un losange de couleur, les mêmes partout). Le Druide
   y fait son travail : il mesure chaque pas du pinceau et chaque image pendant le geste, règle la finesse de la vue
   pour tenir 33 ms (pour la séance seulement : sans accord, sans rien écrire), hésite et attend s'il change trois fois
   d'avis en quatre secondes, et conseille ce qu'il ne règle pas (un pinceau trop lourd, un modèle trop fin). Sucellos y
   gagne les onglets, les panneaux repliables et les losanges de Belnap.*
   *Le créateur (20 décembre, 15 h 50) : retirer définitivement les tests de Gergovie 2 et de Taranis (il a les
   raccourcis) ; Gobatix manque de qualité et de performance ; le Chaudron doit montrer une sphère et un cube de
   présentation, faire professionnel (sans les potions, sans texte familier, sans « Le feu ») ; exporter la toile en
   JPEG ou PNG, le modèle en FBX ou d'autres formats ; remplir, sélection par fenêtre, sélection d'objet et déplacement ;
   des pointes comme griffe, cheveux, paille, cuir, tissu ; plus de finesse, plus de performance ; le Druide à
   l'installation peut-il aider ?
   0.928 : l'essai sans Gergovie 2, Taranis, le pont ni la sonde. Le Chaudron : un présentoir (sphère et cube de la
   matière, éclairés en PBR : rugosité, métal, reflet du ciel et du sol), les panneaux Matériaux, Surface (couleur de
   base, rugosité, métallique, hauteur du relief), Métaux purs, Température de couleur. Les exports : la toile en PNG et
   JPEG (un encodeur JPEG écrit en vtx, vérifié : 50 dB contre le PNG) ; le modèle en glTF binaire (.glb), STL binaire,
   PLY en couleurs, OBJ (vérifiés en Python : bornes, normales, faces). Le FBX est un format fermé : à faire après, et
   à vérifier dans Blender. Cinq pointes : griffe, cheveux, paille, cuir, tissu.*
   *Le créateur (20 décembre, 17 h 23) : une toile plus grande, du 2K, du 4K ; pas de Taranis pour l'instant ; privilégier
   OBJ, STL et un format à nous, pour Gobatix et Belenos.
   0.929 : la toile de 1K, 2K (au départ) ou 4K ; la molette approche et éloigne, le bouton du milieu ou de droite
   déplace ; annuler par tuiles de 64 x 64 (seize gestes) ; le pinceau de la toile va de 1 à 500 points. Mesuré ici
   (deux cœurs) sur 4K : un coup de rayon 200 en 20 ms, la vue entière en 160 ms (16 ms pendant qu'elle bouge), le PNG
   en 1,2 s, le JPEG en 6,5 s (la DCT sur tous les cœurs).*
   *Le créateur (20 décembre, 18 h 50) : il ne voit ni les boutons de taille ni les pointes ; ne plus passer par l'essai,
   lui envoyer Gobatix seul ; ensuite, adapter Gobatix à la carte graphique (Taranis), comme 3DCoat ; que le pointeur
   épouse la surface (l'angle, la position) ; d'accord pour la 0.930.
   0.930 (Gobatix 0.10, vtx inchangé) : la Forge a quatorze outils sur deux colonnes : Fenêtre (un rectangle), Objet (le
   morceau d'un seul tenant), Déplacer (dans le plan de la vue, annulable), Remplir (tout le morceau prend la matière) ;
   la toile : Fenêtre (les outils n'agissent que dedans ; Suppr, Échap) et Déplacer ; le pointeur sur le modèle est un
   cercle couché dans le plan de la peau, à la taille vraie du pinceau, avec la normale. Gobatix livré seul :
   gobatix.exe et ses recettes (forgé pour Windows par vtxc128).*
   *Le créateur (20 décembre, 20 h 25) : le .gob actuel est bien, il suffit de l'enrichir (pas de Bibracte) ; « Pointes
   et motifs » fait planter Gobatix ; la 2D est bonne : peut-elle servir à dessiner le design des programmes et
   d'Ogmios ?
   0.931 (Gobatix 0.11) : le plantage venait du texte du bas, qui cherchait le nom d'une pointe de la toile parmi les six
   formes de la sculpture ; corrigé, et la forme s'échange avec la salle comme le rayon (une pointe ne passe plus en
   sculpture). Un autre défaut trouvé : le format d'export choisi s'écrivait sur la place du matériau (E + 62). Le .gob
   enrichi : des sections nommées après la matière et la peau (MATI, VUEC, TOIL, FINS), les inconnues sautées ; un
   ancien Gobatix lit toujours la matière.*
   *Le créateur (20 décembre, 20 h 46) : supprimer le détour par Lugus pour forger Gobatix pour Windows ; comparer
   Gobatix à 3DCoat et Blender ; d'accord pour que Sucellos lise les toiles ; la finesse réglable partout en 1K, 2K ou 4K
   (la Forge et le Chaudron aussi) ; peut-être reprendre Gobatix depuis le début, fidèle aux outils de 3DCoat, avec un
   design plus personnel à VercinToriX.
   0.932 : « vtx forger prog.vtx -o prog.exe --windows » (ou --linux) écrit le code machine de l'autre système, sans
   Lugus : gobatix.exe forgé ainsi est identique octet pour octet à celui du détour. Sucellos lit les toiles (.toile) et
   les pose (su_image_charger, su_image, su_image_taille ; le magenta pur est transparent). La finesse de la Forge en 2K
   ou 4K n'est pas faite : à décider (la reprise de Gobatix).*
   *Le créateur (21 décembre, 6 h 05 et 6 h 26) : le plan de Gobatix refait de zéro en vtx (claude/gobatix-plan.md) et la
   conception de Sucellos (claude/sucellos-conception.md), dans le projet. Décidé : 64 bits (Gobatix reste « dunon; ») ;
   les noms des salles plus tard, pas trop familiers (le programme sera partagé) ; le langage et l'autonomie d'abord,
   Sucellos ensuite. La chaîne d'amorçage : le langage et l'autonomie → le Gobatix 0.11 sert d'échafaudage (il peint la
   planche du design) → Sucellos → Ogmios sur Sucellos → le nouveau Gobatix, écrit dans ce nouvel Ogmios.*
   *0.933 : les tableaux de structures (« Nom[] », docs/vtx-langage.md, section 15), le premier manque trouvé en relisant
   Gobatix (2 352 accès écrits à la main, aucune structure). `soit maison: Salle[] = [forge];`, `maison[0].outils[1].nom`,
   `pour o dans t`, un champ `outils: Outil[]`, une fonction qui prend ou rend un `Outil[]`, `geo.Pt[]` d'un module
   `comme`. Seul un Nom (ou nul) y entre ; `trier` et `somme` refusés ; un tableau de Pt là où l'on attend un tableau de Q,
   refusé. Deux passages sans instruction (`__lire_ref:Nom`, `__ranger_ref:Nom`) : les mêmes mots qu'un tableau
   d'entiers, dans vtx128.py et vtxc128 ; Lugus, la forge et le code machine (avec et sans « dunon; ») la même sortie ; le
   ramasse-miettes garde ce que le tableau tient. tests/test_tableaux_structures.py ; exemples128/tableaux_structures.vtx.
   La vérification complète (--deux, 136 minutes) : 4 étapes en échec, toutes déjà en échec sur la 0.932 (vérifié sur
   la 0.932 intacte, rien de la 0.933 n'y touche) : exemples128/codon.vtx dans Gobannos (« une adresse hors des pages
   traduites ») et dans l'ADN rangé en vtx (pas octet pour octet la référence) ; la forge écrite en vtx (« entier_32,
   dunon (0.877) », la dernière sortie 1 contre 0) ; le catalogue (le test attendait le cube plein d'avant 0.918 : il
   plantait, corrigé ; restent deux contrôles d'avant le format creux, chimie/adn.py écrit encore le cube plein). À
   reprendre dans l'ordre du langage.*
   *0.934 : les quatre échecs de la 0.932 corrigés, et trois défauts du Druide vus dans le nemeton du créateur. Gobannos :
   sa table de pages couvre aussi l'étage 1 à 2^44 (les tableaux posés par vtxc128 depuis la 0.913) ; codon.vtx passe.
   vtx128.py pose les `tableau t[N];` de principal comme vtxc128 (même ADN, octet pour octet). La forge écrite en vtx :
   `.<` signé sur deux entier_32 sous « dunon » (le Rust rendait 0 au lieu de 1). spu64.py écrit les cubes 128 au format
   creux (VTXCR128) et lit les deux formats. Le Druide : quitter() et une erreur de la voie B non rattrapée écrivent la
   page de fin (« fini », plus « n'a pas fini ») ; le rythme ne compare que les lancements de la même forge (la
   signature : l'essai de Gobatix « plus lent de 176 % » venait de deux forges différentes), et dit « forgé de nouveau »
   sinon ; les pages au nom abîmé (« add(5 », « ===== »…) sont mises à part et listées ; la réponse à « cle » dit si la
   phrase est bien celle de la clé, et quoi faire si elle est perdue. Rappel : Lugus est le fonctionnement en 128 bits
   de vtx et rien d'autre ; l'émulateur en Rust est « la machine Rust (lugus.exe) ».*
   *0.935 : les énumérations et « selon » par valeur (docs/vtx-langage.md, section 16). `enumeration Outil { pinceau,
   gomme, pipette = 7 }` nomme des entiers, écrits `Outil.pinceau` ; `Outil` sert de type. `selon x { 0 { … } 1, 2 { … }
   RAYON_MAX { … } Outil.gomme { … } autre { … } }` : la première étiquette dit le genre (vrai, faux, inconnu, variable :
   la valeur sue d'avant, inchangée ; sinon des cas par valeur). Sur une énumération, les noms nus (`gomme { … }`) ; sans
   « autre », le compilateur refuse le cas oublié et le nomme. Une suite de si : les mêmes mots par vtx128.py et
   vtxc128 ; la machine Rust, la forge et le code machine (avec et sans « dunon; ») la même sortie ; `geo.Outil.pinceau`
   d'un module « comme ». Trouvé en route : la machine Python (spu128.py) plantait à l'ouverture d'un fichier quand un
   dossier était donné (un « import os » local rendait « os » local à toute la fonction des services) : retiré.
   tests/test_enumerations.py ; exemples128/enumerations.vtx.*
   *Le créateur (21 décembre, 15 h 46) : les énumérations commencent à 1, 0 est l'inconnu ; « il faut compléter le
   langage, le développer à fond ».
   0.936 : (1) 0 est l'inconnu d'une énumération : les valeurs commencent à 1, `= 0` est refusé, `Outil.inconnu` vaut 0, un
   champ jamais rempli est inconnu (plus le premier outil sans rien dire) ; un `selon` sur une énumération demande sa
   branche `inconnu` comme les autres (sans « autre ») ; le genre d'un `selon` se lit sur toutes ses étiquettes.
   (2) Le relatif dans une structure (`x: relatif`) et le tableau de relatifs (`relatif[]`, en variable, paramètre,
   résultat, champ ; `pour v dans t` donne des relatifs) ; un nom de champ relatif ici et pas là est refusé. vtx128.py
   connaît enfin le relatif (la passe typer_relatifs portée) : fannkuch et exemples/premiers/relatifs.vtx donnent les
   mêmes mots par les deux compilateurs. (3) Les cubes nommés et les régions d'un module « comme » sont les siens
   (`@ca.relief[i]`, `@ca.notes[i]`), sans heurter ceux du programme ; les messages disent `ca.notes`. Tests :
   test_relatifs.py, test_modules_cubes.py ; exemples128/relatifs.vtx. Reste noté : vtx128.py compte la ligne d'une
   erreur dans le texte assemblé (module inséré), vtxc128 dans le fichier.*
   *Le créateur (21 décembre, 19 h 28) : d'abord les manques du langage, ensuite l'autonomie ; (19 h 45) le Druide est
   l'IA spécialisée des programmes, encore jeune ; (19 h 47) « le cube du druide aurait dû garder les preuves… ».
   0.937 : (1) La preuve d'une mort : le code machine recopie ce qu'il écrit sur la sortie des erreurs pendant qu'il
   s'arrête (un indice hors du tableau, le tas plein, une écriture dans l'ADN…) ; sa page du nemeton dit « etat erreur »
   et « erreur … » (le message, la ligne) ; le lancement suivant compte la mort (« morts N ») et garde
   « derniere_erreur … ». Le tas plein écrit aussi sa page (la réserve du ramasse-miettes, inutile à un programme mort,
   devient un bloc libre). Le code de sortie (1) et le message ne changent pas. Le Druide de l'utilisateur range la
   preuve dans son cube (cube128-druide, fréquence 4106 : par programme, le texte de l'erreur), la santé dit « mort
   sur … », le journal pour Claude la porte une fois. (2) L'agent des modules sans déchets : il lisait le rôle d'un
   module en fabriquant un texte par caractère (5,68 millions de mots laissés au tas pour 70 modules) ; un tampon
   d'entiers, et le registre joint une fois : 207 000, le même registre. Le plantage de l'essai 0.936 (« indice 60,
   tableau de 32 ») ne s'est reproduit nulle part ; il dépendait de l'état du tas, que l'agent ne remplit plus.
   (3) Le vrai type des énumérations : un `Outil` ne reçoit qu'un `Outil` ou `Outil.inconnu` (soit, =, champ,
   construction, argument, retour) ; `selon` sur une expression d'énumération connue en sait le type ; les fonctions
   sont lues d'avance ; les mêmes refus dans les deux compilateurs. Tests : test_preuve_mort.py, test_enumerations.py.
   Trouvés en route, notés pour la suite : les deux compilateurs comptent la ligne d'une erreur d'exécution dans le
   texte assemblé des modules, et pas de la même façon (druide/utilisateur.vtx : 329 mots différents) ; la récursion
   sans fin n'est arrêtée ni par le code machine ni par la machine Rust.
   La vérification complète (--deux, 159 min) : 79 étapes sur 80 conformes ; l'autre (la forge écrite en vtx) sur un
   seul mot de mémoire, intermittent : une fermeture « dure D » range l'heure de sa naissance, 0 ms d'ordinaire, plus
   sur une machine chargée (le code date de la 0.859n). Le test l'admet pour ce programme seul ; rejouée : conforme.*
   *Le créateur (22 décembre, 5 h 48, l'essai 0.937 conforme) : la preuve devrait vivre dans un cube indépendant, puisqu'elle
   doit être effacée un jour ; il doute du Druide (« un agent IA capable d'augmenter les performances… c'est peut-être
   nul comme idée ») et cherche un appui scientifique. Proposé par Claude : le cube `preuves` ; le Druide gardien ; les
   codons synonymes (la superoptimisation : des suites d'instructions équivalentes, essayées, vérifiées, mesurées) à
   essayer au chantier de l'optimisation. (5 h 52) : « Fais les manques du langage, on verra le druide après : avant et
   pendant l'optimisation. »
   0.938 : (1) la ligne juste dans un programme à modules (la ligne dans son fichier, le rang du module) : le Druide de
   l'utilisateur donne les mêmes mots par les deux compilateurs. (2) Outil.nom(o), Outil.de(n), Outil.du_nom(t).
   (3) Les tableaux de tableaux (flottant[][], texte[][], Nom[][], relatif[][], logique[][], entier[][]), texte[] qui
   s'écrit, les champs flottant[] et logique[], le type attendu d'un tableau écrit ; pour i, x dans t. Trouvé en route :
   trier, contient et indice d'un tableau de textes comparaient les adresses. (4) Les constantes tableaux : fabriquées
   une fois, gardées par le ramasse-miettes, en ADN. Noté, ancien : avec « dunon; », les deux compilateurs ne donnent
   pas les mêmes mots pour les tableaux de flottants (la largeur du flottant), vérifié sur la 0.937 (gobatix.vtx,
   entier128_dunon.vtx) ; la récursion sans fin n'est pas arrêtée ;
   pas encore de tableau d'Outil. Vérification : 80 étapes sur 82 ; les deux autres étaient des témoins à refaire, rejoués
   conformes : les empreintes de 20 programmes au hasard compilés sans optimiser (le prélude a 241 mots de plus, les
   adresses se décalent ; les 78 sorties n'ont pas bougé), et les mots embarqués du conseiller (outils/druide.sh).*
   *Le créateur (22 décembre, 9 h 39, l'essai 0.938 conforme) : « maintenant l'autonomie et la correction. Si tu peux faire
   de VercinToriX le meilleur langage que même toi, Claude, tu pourrais envier… »
   0.939 : (1) La correction : les mêmes mots par les deux compilateurs partout, `dunon;`, `tracer;`, `taranis;` compris (408
   programmes comparés). (2) L'autonomie, premier pas : l'outil vtx (`vtxc/vtx.vtx`), sorti du compilateur, fait sans Rust ce
   que lugus.exe faisait seul : juger les exemples et les promesses avant de forger ; ranger, relire, réparer, transcrire,
   l'ARNc, le hex, le cube, la carte, le catalogue, l'empreinte ; lancer un .adn, un .arn, un .hex, un .cub. Pour cela : un
   programme est aussi un module (son principal est laissé de côté) ; un ADN porte ses modules (le texte assemblé) et le sceau
   de son texte ; un module qui écrit son « nouveau » a son tas ; le compilateur sait compiler plusieurs fois de suite et rendre
   sa mémoire ; la machine des mots écrite en vtx a les fichiers, les arguments, les commandes, le réseau. (3) `construire`
   refait l'outil ; un père d'avant la 0.939 passe par un pont d'une génération. Contrôles : 236 programmes du dépôt rangés par
   l'outil et par la machine Rust, le même ADN octet pour octet, les mêmes phrases ; l'exécutable Windows construit par le vtx
   0.938 du créateur (sous Wine) est celui forgé sous Linux, octet pour octet. Trouvé en route : `outils/renouveler.sh` ne
   faisait plus rien (vocabulaire.py l'arrêtait) ; les données de 128 bits d'un programme (Ogmios) étaient mal rangées par la
   première version de l'outil. Reste, pour la 0.940 : la patrouille et les témoins pendant l'exécution, les souvenirs
   (éprouver, apprendre, oublier), « pourquoi ». Notés : le tableau d'une énumération (`Outil[]`), la récursion sans fin,
   quelques messages qui diffèrent entre les deux compilateurs, les cubes sur disque dans la machine des mots.*
   *0.940 (22 décembre, livrée avec la 0.939, qui n'a pas été essayée seule) : (1) L'autonomie, second pas : `pourquoi`,
   `apprendre`, `oublier`, `eprouver` dans l'outil ; les souvenirs d'un lancement à l'autre en code machine ; un ADN rangé de
   nouveau hérite de ses épreuves ; la patrouille : un exécutable se relit au départ et à la fin, une réaction à isotope lourd à
   chaque entrée et sortie. Plus rien n'attend la machine Rust. (2) Trois erreurs silencieuses, anciennes, trouvées en
   route : les souvenirs des réactions et les copies des tableaux cumulés partageaient un cube (0.859l) ; un tableau de flottants ou
   de textes, un relatif, pris par une fonction sans nom, y perdait son type (0.859n) : la case rendait ses bits ; une variable qui
   reçoit une fonction n'en prenait pas le type (0.6w) : `soit g = moitie; g(5.0)` rendait un nombre faux. (3) Le langage : `b.geste(2.0)`,
   `compose(f, g)` ; une virgule est demandée entre deux arguments ;
   la portée d'une variable est son bloc ; une récursion sans fin s'arrête et dit sa ligne ; un tableau, une structure, une
   énumération se montrent comme ils s'écrivent ; `[p, q]` est un `Point[]` ; `entier[]` écrit se souvient d'être un tableau ;
   le message d'une valeur du mauvais type dit les deux types. Reste noté : le tableau d'une énumération (`Outil[]`), « pourquoi »
   pour tout le code, `vtx refaire` (un ADN abîmé au-delà de ses témoins, dont le texte est vrai), l'heure locale.*
   *0.941 (22 décembre, livrée avec la 0.939 et la 0.940) : (1) `nul` : lire ou écrire un champ d'une référence nulle, la
   longueur d'un texte jamais posé, s'arrête et dit sa ligne, dans les six machines (avant : Lugus y lisait le code du programme,
   le code machine zéro). Les 64 premiers mots de l'étage 0 ne se lisent pas. Trouvé parce que le compilateur lui-même lisait le
   nom d'un appel qui n'en a pas (`b.geste(5)` par la forge en Rust : une boucle sans fin). Chasse faite ensuite : l'outil sur 324
   programmes, et 240 programmes joués, aucune référence nulle. (2) L'ordre des déclarations ne compte pas ; une constante écrite
   deux fois avec deux valeurs est refusée ; une constante d'énumération garde son type. (3) Le pont d'un père d'avant la 0.939
   trouve `pourquoi.vtx` et `epreuves.vtx`. La vérification complète (143 min) : 93 étapes sur 94 ; l'autre, le témoin de
   la paillasse, ne connaissait pas l'exemple neuf `souvenirs.vtx` : rangé, rejoué, conforme. Graine identique.*
   *0.942 (22 décembre, les manques notés, finis avant l'optimisation) : (1) `vtx pourquoi` pour tout le code : la machine des mots,
   en vtx, porte une ombre (pour chaque registre et chaque mot, l'événement qui a fait sa valeur) ; chaque valeur montrée, ou la
   variable demandée, est remontée de ligne en ligne : paramètres, champs, cases, tours de boucle, la condition qui l'a laissée
   passer ; rien n'est ajouté au programme ; environ deux millions d'instructions par seconde. (2) `Outil[]`, le tableau d'une
   énumération, dans les deux compilateurs. (3) `vtx refaire` : un ADN abîmé au-delà de ses témoins, refait depuis son texte si le
   sceau de celui-ci est vrai, identique octet pour octet à l'original. (4) `heure_locale()`, `decalage_local()`,
   `environnement(nom)` : dix fuseaux, 160 moments chacun, comme Python. (5) `soit s = 0;` puis un texte : un texte (avant, il se
   montrait comme un nombre). (6) Le Druide : ses conseils bien comptés ; une mort est guérie après trois lancements finis de suite
   depuis elle. (7) La machine Rust nomme la fonction où elle s'arrête. La vérification complète (162 min) : 96 étapes sur 97 ;
   l'autre, la patrouille : un bit abîmé dans le décodeur d'adresses arrête bien le programme, sans résultat, mais avec un autre
   message que celui que l'essai attendait ; le critère de l'essai corrigé (arrêté, et aucun résultat), rejoué, conforme. Graine
   identique. Reste noté : le 65e champ de `nul` n'est pas vu ; la machine des mots sous Windows rend le temps universel (à la
   0.943, une fois que le père connaîtra le service 62) ; les cubes sur disque dans la machine des mots.*
   *0.943 (23 décembre, les manques d'abord : « qu'il rivalise, dans sa richesse, avec Rust ») : 66 façons d'écrire de Rust essayées ;
   un quart passait, les deux tiers maintenant. (1) L'écriture (docs/vtx-langage.md, section 33) : `+=`, `1..=5`, `par -1`, les
   étiquettes de boucle, `si` et `selon` qui rendent une valeur n'importe où, plusieurs résultats, valeurs par défaut, arguments
   nommés, `f"{x:.2}"`, `t[a..b]`, `Point { x, ..p }`, `f(x) sinon v`… : réécrits dans le langage d'avant, aucune machine n'a changé.
   (2) Les types que l'on n'écrit pas (section 34) : devinés de tout le programme, une version par type (`plus_grand` pour des
   nombres, des flottants, des textes) ; `[]` va avec n'importe quel tableau ; ce qui se contredit est refusé, à la ligne ; chaque
   valeur à sa place (110 cas essayés : `majuscules(3)`, `ajouter(noms, 2)`, `si "a"`…, 100 refusés, avec la raison). Avant,
   `filtrer` sur des textes, `retour [];` dans une branche, un tri fusion de textes montraient des adresses, sans rien dire. (3) Une
   fonction ou un champ ne prend plus un nom de la logique (`fusion`). (4) Plus de 4 Go de mémoire : dit (avant, la table des pages
   pleine se cherchait sans fin ; trouvé en compilant vtx par lui-même). (5) L'heure du lieu dans la machine des mots. Une trentaine de
   petits programmes écrits comme en Rust ont trouvé la moitié de ces fautes ; les programmes au hasard en ont trouvé deux que les 407 du
   dépôt ne voyaient pas (le `sinon` d'une réaction, un entier_32 avec un entier). La
   vérification complète, jouée deux fois (326 min, puis 192 : l'outil n'est plus forgé à chaque étape) : 98 étapes sur 99 ; l'autre, les
   tableaux de la 0.938 : son essai rangeait exprès un nombre dans un texte[], ce que vtx refuse maintenant ; l'essai corrigé, rejoué,
   conforme. Graine identique. Restent à la 0.944 : l'énumération qui porte
   des données, les méthodes, les structures pour tous les types, les interfaces, `?`, les opérateurs, un uplet dans un tableau ; à la
   0.945 : ensembles, files, JSON, entiers de 8 et 16 bits, fils et canaux, avertissements.*
   *0.944 (24 décembre : « VTX est un clone de Rust… comment faire de VercinToriX un langage bien à lui ? », « moins sensible à la casse ? voire
   pas ? », « c'est surtout l'écriture qui me fait de la peine », « tu peux même utiliser le Druide pour ça ») : la grammaire de vtx
   (docs/vtx-langage.md, section 35 ; docs/vtx-grammaire.md pour le pourquoi). Son principe : que sait-on, qui l'a dit, et que fait-on quand on
   ne sait pas ? (1) Quatre phrases : dire (`x est E`, `x est E d'après S`), changer (`x devient E`), transformer (`E -> f -> x`), demander
   (`x ? { … }`, les quatre réponses exigées) ; `pourquoi x`. (2) Écrire léger : la fin de la ligne finit la phrase, le retrait fait le bloc
   (plus d'accolades), `rend`, `afficher "a", b`, pas de `principal`, les majuscules ne comptent plus, les accents sont tolérés ; `pour i de
   1 à 5`, `répéter 3 fois`, `tant que`, `si … alors`, `demander`. Le retrait est venu d'une trentaine de programmes écrits comme un
   débutant : deux lignes en retrait sous `si x > 3 :` passaient sans rien dire, et la seconde était toujours jouée. Un programme d'avant
   garde exactement ses mots : 319 programmes sur 322, réécrits par une machine sans accolades, donnent les mêmes mots, les trois autres
   étaient attendus. Tout est réécrit dans le langage d'avant : aucune machine n'a changé. (3) `vtx corriger` : le Druide relit les mots mal écrits
   (la main, le clavier français, l'oreille), garde l'original, retient ce qui a marché ; le compilateur, lui, propose et ne devine
   jamais. D'abord un mot à la fois, 38 programmes abîmés sur 100 réparés ; puis tous les mots relus d'un coup, avec la place de chacun : 253
   sur 260 (des fautes simulées). (4) Trois erreurs qui passaient sans rien dire, trouvées en abîmant des programmes : la case d'une
   fonction (`reste[0]`), la valeur d'une fonction qui ne rend rien, un champ inconnu qui arrêtait le compilateur. Dix programmes réécrits
   à la main (exemples128/phrases) : la même sortie. Dans Ogmios, Entrée après `:` avance d'un cran, Retour arrière recule d'un cran. Le
   prix : un gros programme se compile en environ un quart de temps de plus (Gobatix).
   La vérification complète, jouée deux fois. La première : 98 étapes sur 100 ; la grammaire neuve prenait le mot `region`
   pour une faute de frappe (avec `cumulant` et deux autres). Corrigé dans les deux compilateurs, tout refait. La seconde, en deux voies à la
   fois (130 min) : 99 sur 100 ; l'autre, une promesse rompue sur trois cœurs, demande des cœurs libres : rejouée seule trois fois, conforme.
   L'essai Windows rejoué en entier sous Wine depuis le vtx 0.943. Point fixe de l'outil, graine identique. Reste à juger : le créateur n'a pas
   encore écrit son programme à lui dans cette grammaire. Viennent à la 0.945 : l'affinité, les valeurs à plusieurs formes, le doute qui traverse la flèche,
   l'égalité et la copie des structures ; à la 0.946 : ensembles, files, JSON, petits entiers, avertissements.*
   *0.945 (24 décembre, 19 h 27 : « vu qu'Ogmios n'est pas fonctionnel avec ce programme, je ne peux pas essayer d'en écrire un ») : écrire
   un programme, dans Ogmios 0.6. Ce qui l'arrêtait, lu dans son dossier : ouvert d'un double clic, Ogmios prenait le `vtx.exe` du
   8 décembre, d'avant la grammaire ; « Nouveau » rouvrait un vieux `nouveau.vtx`. Son programme était `bonjour.vtx`, un guillemet effacé avec
   le `\n` : c'est maintenant le premier essai de tests/test_ecrire.py. (1) Ogmios prend le vtx d'à côté, le plus neuf d'abord ; une page
   neuve a un nom que personne n'a, et dit comment commencer ; le texte a toute la place tant qu'il n'y a pas de réaction (le bouton
   « Paillasse » l'ouvre) ; le menu « Phrases » (14 tournures) ; Tab finit le mot ; les signes vont par deux ; la faute se lit au bout de sa
   ligne ; « Corriger » fait relire le Druide, « Annuler » défait ; une case pour répondre à `demander` (« vtx souffler » porte la réponse par
   un tube) ; la paillasse et le pas à pas lisent les blocs en retrait. (2) `corriger` remet un guillemet, une parenthèse, un crochet : il
   essaie les places, le compilateur choisit (162 sur 167 ôtés au hasard ; la première façon, tout à la fin de la ligne : 39 sur 114) ; il
   appelle une fonction que rien n'appelle. (3) `« Bonjour »`, `“Bonjour”`, un `;` de trop. (4) Trouvé en chemin, dans le code machine : tout
   le texte attendait la fin du programme ; la question de `demander` paraissait après la réponse, et 16 Mo de texte arrêtaient tout. Il part
   maintenant à mesure. Chez lui reste à voir : le tube sous le vrai Windows (Wine 9 joue un tube l'un après l'autre : essayé sous Linux, et
   à moitié dans l'essai). La vérification complète : 101 étapes, toutes conformes.*
   *0.946 (25 décembre) : la vitesse, et rien d'autre. Le créateur, à 4 h 31 : « si le nocode ne ralentira aucun programme, on peut continuer ;
   sinon on arrête ». Mesuré : 96 programmes sur 96 donnent le même code machine, écrits à l'ancienne ou en phrases ; une tournure était
   vraiment plus lente, `pour i de 1 à N` (23 %) : la borne était recalculée à chaque tour. Corrigé dans les deux compilateurs (`de 1 à 5`
   devient `1..6` quand la borne est écrite). L'écriture simple reste donc. La compilation, elle, a reculé, et plus que le « quart de
   temps » annoncé à la 0.944 (mesuré de la 0.943 à la 0.944) : depuis la 0.942, Gobatix se compile en 4,2 s au lieu de 2,9, et vtx lui-même
   en 25 s au lieu de 12 (sous Wine).
   Le code machine : les entiers de 128 bits calculent dans les registres (`v = v op E`), un petit nombre écrit ne passe plus par la
   mémoire, la boucle `pour` avance et compare directement : boucles d'entiers, 0,763 s puis 0,404 s, et 1,384 puis 0,970 ; bancs : adn −14 %,
   crible −11 %, tri −6 %. Le quaternaire de 64 bits : son chemin rapide (le processeur fait l'opération, vtx remet le résultat sur la grille
   en base 4) restait fermé aux programmes en 128 bits, c'est-à-dire à tous ceux qui n'écrivent pas `dunon;`. Ouvert : Mandelbrot en `flottant_64`,
   0,494 s puis 0,192 (même compte, 63528). Règle rappelée par le créateur à 4 h 49 : « le quaternaire est indispensable pour vtx », jamais
   retiré, sauf pour une traduction de compatibilité.
   Contrôlé : la vérification complète, 101 étapes conformes, aucun témoin refait ; les 186 programmes en code machine rendent ce que rend Lugus ;
   1 650 programmes d'entiers et 782 programmes à virgule tirés au hasard donnent les mêmes bits avec l'ancien et le nouveau vtx ; point fixe,
   graine identique.
   Une erreur de jugement corrigée : `flottant` (128 bits) était dit « 50 à 165 fois plus lent que le C », mais contre le `double` de C, qui
   a deux fois moins de chiffres. Contre `__float128`, de même précision (trois millions d'opérations) : addition 43 ms contre 54, produit 54
   contre 62, division 136 contre 106. Le quaternaire n'est pas lent ; il calcule plus de chiffres. Un jeu se fait donc en `flottant_64` ou
   `flottant_32`. Reste lent : les nombreux petits objets (binary-trees, sept fois). Manque vu : le tableau
   `flottant_64[]`. Ce qui était promis à la 0.945 (l'affinité, les formes, les ensembles, le JSON) passe après l'optimisation. Mises de côté
   pour Ogmios, à la demande du créateur (4 h 44) : les cases de la paillasse à élément chimique, chacune une condition, un témoin ou une règle que
   le compilateur vérifie.*
   *0.947 (25 décembre) : les tableaux de nombres à virgule ont leur largeur. (1) `flottant_64[]`, `flottant_32[]` dans les deux compilateurs,
   avec tous les mots de la bibliothèque, les dictionnaires, les champs, les tableaux à place fixe. La règle : un nombre écrit sans lettre
   n'a pas de largeur à lui, il prend celle de sa place (docs/vtx-langage.md, section 37) ; un nombre plus large ne se coupe pas sans qu'on
   l'écrive. (2) En chemin, des erreurs qui passaient sans rien dire, toutes d'avant : `tableau t[3];` dans principal perdait le type de ses
   cases et n'était pas vérifié (un indice trop grand écrivait à côté), et y ranger un texte le cachait au ramasse-miettes ; un tableau
   neuf qui se remplit de lui-même (`t[1] = t[0] * t[0]`) restait un tableau d'entiers ; `w[0] = [1, 2]` montrait une adresse ;
   `plier` en flottant_64, `prolonger(t, [1, 2])` et `produit_scalaire([1, 2, 3], …)` rendaient « inconnu ». `abs(x) < 0.1` et `abs(x) / 2.0`,
   refusés jusque-là en code machine, passent. (3) Le code machine : le tas est d'un seul tenant, à une place connue dans l'exécutable (272 Mo
   réservés, que le système ne donne qu'à mesure) : une case se lit sur place, vérifiée. Cent millions de cases lues : 0,68 s puis 0,17 ; lues et
   écrites : 1,26 puis 0,36. Un produit de matrices en `flottant` : 0,35 puis 0,21 ; en `flottant_64[]` : 0,16. Les petits objets
   (binary-trees) : 0,41 puis 0,22 ; nbody : 0,89 puis 0,67. Un bloc neuf se met à zéro d'un coup, plus mot à mot. Une case ou un champ
   entre dans un calcul de `flottant_64` comme une variable. Les tableaux serrés servent aussi aux programmes qui écrivent des textes.
   fannkuch perd 4 % : ses tableaux sont maintenant vérifiés. La compilation n'a pas bougé (Gobatix : 2,02 s puis 2,05) : c'est l'étape
   d'après. Trouvé en contrôlant et laissé à la 0.948, pour ne pas cumuler (la 0.946 l'avait déjà) : un `relatif` négatif perd son signe en
   devenant flottant, sans rien dire (`soit a: relatif = -3; soit x: flottant = a;` donne 3,4e38 ; de même dans un calcul, un argument, un
   champ, une case ; `flottant_signe(a)` est juste).
   Contrôlé : la vérification complète, deux fois. La première a trouvé un refus perdu (`flottant[][]` acceptait un tableau de textes) et la
   forge Python cassée : corrigés, tout refait. La seconde : 101 étapes conformes, dont une rejouée seule (un fichier d'essai de l'autre voie,
   vu en passant). Vingt et un témoins refaits : l'empreinte de programmes tirés au hasard et compilés sans rien retirer du prélude, qui a
   grandi ; aucune sortie n'a changé. Les deux compilateurs donnent les mêmes mots sur tout le dépôt ; plusieurs centaines de programmes de
   tableaux, 600 d'entiers et 620 à virgule, tirés au hasard : aucun écart. Point fixe, graine identique ; l'essai Windows entier sous Wine
   depuis la 0.946.*
   *0.948 (25 décembre, soir) : le signe, et plus de nombres de 32 bits. (1) Un entier devient flottant tel qu'il s'affiche, avec son signe.
   Trouvé d'abord sur le `relatif`, le défaut était plus large : `soit n = 2 - 5;` s'affichait -3, mais `n * 0.5` donnait 1,7e38, sans un mot.
   Juste maintenant partout : un calcul, un argument, un champ, une case, `flottant(n)`. Un relatif se mêle aux flottants (`r < 1.0`,
   `r / 2.0`). `racine(9)`, `sinus(2)` : un entier y entre avec tous les chiffres du flottant (15 seulement avant ; et `racine(9)` était refusé en
   code machine). (2) À la demande du créateur (« c'est du 128 ou 64, lugus ou dunon. Jamais 32 ») : `entier_32`, `flottant_32`, `5S`,
   `1.5S` n'existent plus ; le message dit quoi écrire. Sont partis avec eux 168 fonctions de la bibliothèque, un jeu de routines en
   assembleur, la largeur 32 de Lugus et ses quatre instructions à voies flottantes, dans la machine de référence, la machine Rust, Lugus en
   vtx et Gobannos. L'outil passe de 10,35 à 10,02 Mo. Le 32 bits ne gagnait rien : sur le PC du créateur, le même calcul prenait 53 ms en
   `flottant_32` et 54 en `flottant_64`. Reste ce que les autres écrivent en 32 bits (couleurs, `.glb`, `.stl`, la carte), à la sortie seulement.
   Contrôlé : la vérification complète a trouvé deux choses que mes essais n'avaient pas vues. Ogmios s'arrêtait à l'ouverture (deux trous dans
   sa table de mots, laissés par `entier_32` et `flottant_32` : leur place est à `relatif` et `dico`) ; Lugus en vtx, qui a besoin d'une
   conversion sans signe, rendait trois lignes fausses sur 600. Un essai réécrit en a montré une troisième : la lettre provisoire d'une largeur
   se confondait avec « on ne sait pas » dans un dictionnaire (vtx128.py). Corrigé, rejoué. Les deux compilateurs donnent les mêmes mots sur tout le dépôt ; le témoin est refait (32 entrées : des
   programmes au hasard, qui ne tirent plus de 32 bits, et deux essais réécrits).
   Vu en passant, pour la suite : `soit n = -1; si n < 5` est faux. L'entier s'affiche avec son signe, mais se compare sans lui ; c'est voulu depuis
   la 0.874 (« pour ne rien changer aux programmes d'avant »), et c'est encore une réponse fausse qui ne dit rien.
   Décision du créateur (18 h 49) : la 0.949 sera celle des erreurs en quatre valeurs, avant la vitesse de compilation.*
   *0.949 (26 décembre) : un entier compte son signe partout. Décision du créateur (« je dirais oui, puisque la variable est présente dans
   les entiers comme les flottants »). `soit n = -1; si n < 5` était faux ; `-7 / 2` donnait un nombre à trente-huit chiffres. Maintenant `<`,
   `<=`, `>`, `>=`, `/`, `%`, `min`, `max`, les bornes d'un `pour` et le tri comptent le signe. `>>` glisse toujours les bits (`.>>` le nombre).
   Quand les deux côtés sont prouvés positifs, le compilateur garde l'instruction d'avant : rien n'est plus lent pour eux. **`hex;`** en tête
   d'un fichier : ses entiers sont des mots du cube, des couleurs, des bits, sans signe (comme avant) ; il ne vaut que pour ce fichier.
   Quatre programmes du dépôt avaient tort sans le dire et sont corrigés ; les grands (Belenos, Gobatix, les jeux, Ogmios, la forge) portent
   `hex;` en attendant leur nouvelle version. Prix mesuré : une division dont le signe n'est pas prouvé coûte de 0 à 17 % de plus.
   Contrôlé : la vérification complète a trouvé la forge Python restée sans signe (elle a son propre chemin, et la carte graphique avec
   elle), Ogmios refusé à l'installation (deux `hex;` dans un même texte), et une réparation de `vtx corriger` qui comptait sur -1 très grand.
   Corrigés, rejoués ; la forge Python a maintenant son essai du signe. Les deux compilateurs donnent les mêmes mots sur tout le dépôt.
   Témoin refait : 22 programmes tirés au hasard (leurs mots, pas leurs sorties). Vu là, et laissé à la 0.950 : quand un programme a deux
   erreurs, vtx peut dire la seconde d'abord, là où le compilateur Python dit la première.
   Son ordre pour la suite (5 h 25) : les erreurs en quatre valeurs ; la vitesse, avec les quatre valeurs, l'ARN et l'ADN, le U de
   l'hypothèse, le hex et les petits objets ; le Druide branché ; le dessin de Sucellos ; Ogmios sur Sucellos, avec le chat du Druide ; le
   nouveau Gobatix ; la 1.0, et un GitHub propre. Bardos, l'autre chat, après tout cela.*
   *0.950 (26 décembre) : les erreurs en quatre valeurs. Ce qui peut manquer (une case, un diviseur, un fichier, un nombre dans un texte, une
   clé, un maillon nul) se demande, sur n'importe quelle expression : `E sinon v`, ou `E ? { vrai(v) : … faux : … inconnu : … variable : … }`.
   Faux : on sait qu'il n'y en a pas ; inconnu : personne n'a rien dit ; variable : deux réponses contraires. Une seule question pour tout le
   calcul : le premier doute est la réponse, une fonction dont un argument manque ne se joue pas, l'autre valeur ne se calcule que si elle
   sert. Sans question, vtx ne ment plus : `5 / 0` (avant : -1), `7 % 0` (7), `nombre("abc")` et `premier([])` (0) arrêtent le programme et
   disent la ligne ; un fichier en `hex;` garde l'ancien résultat. Prix de la division regardée : rien de mesurable.
   Trouvé en contrôlant : `notes[7] sinon "rien"` affichait une adresse (refusé maintenant, avec ce qu'il faut écrire ; `f(x) sinon` le faisait
   depuis la 0.943) ; une case de `flottant_64[]` refusait tout `sinon` ; une fonction « : T? » ne demandait pas ses propres arguments.
   Contrôlé : 320 programmes de demandes tirés au hasard, contre un calcul refait en Python : aucun écart.
   Idée gardée pour la vitesse : `hypothèse { … } sinon { … }`, qui s'efface d'elle-même si une de ses opérations manque.*
   *0.951 (26 décembre) : la vitesse. L'ARN d'un moment : ce qu'un tour de boucle prend dans la mémoire et ne garde pas est rendu d'un coup à la
   fin du tour, sans ramasse-miettes (les arbres binaires du Benchmarks Game : 173 ms, puis 16 ; C : 35). Les petits objets : un champ se lit sur
   place, un objet se prend en quelques instructions. Le Hex : `trier` range par casiers, deux chiffres hexadécimaux à la fois (un million
   d'entiers : 560 ms, puis 150). Diviser par un nombre écrit : une multiplication. Les petits tableaux posés : au plus serré (fannkuch : 87 ms,
   puis 30 ; C : 18).
   Trouvé en contrôlant : une boucle « en bandes » dont le corps prend dans la mémoire donnait parfois un résultat faux (deux fils recevaient la
   même place, depuis la 0.860) : elle se joue maintenant sur un seul fil. Une variable posée dans un « si » et relue au tour suivant garde sa
   valeur (un tour qui la lit n'est pas de l'ARN). Un fichier écrit de plus de 64 Mo perdait sa fin sans un mot (depuis la 0.859) : il est
   entier.
   Essayé, retiré : une table des places des pages ; la compilation y perdait.
   Vu pour la suite : le tas s'arrête à 5,7 millions de mots (91 Mo) ; un tableau de vingt millions de cases n'y tient pas.*
   *0.952 (26 décembre) : le grand tas. Un milliard de mots au lieu de 5,7 millions, sans rien écrire : `tableau(100000000)` marche. L'adresse
   d'un mot de vtx est sa place dans la machine, un chiffre hexadécimal plus à gauche : une case, un champ se lisent sans rien chercher. La
   mémoire ne se prend qu'à mesure ; le ramasse-miettes passe quand le tas a doublé. Le compilateur a sa propre fenêtre. Un programme qui ne
   fixe rien (pas d'ADN) ne regarde plus les brins.*
   *0.953 (27 décembre) : les flottants de 64 bits. L'arrondi sur la grille des quits se fait avec un nombre témoin, la puissance de 4 qui suit le
   résultat : deux opérations au lieu de trente instructions, au même dernier quit. Une variable à virgule reste dans son registre tant qu'elle ne
   sert qu'à calculer. Un tableau regardé dans une boucle calme se lit par une vue. Une petite fonction se recopie à la place de son appel.*
   *0.954 (27 décembre) : le Druide partage le travail. Une boucle dont les tours ne se gênent pas se joue sur tous les cœurs, sans rien écrire : vtx le
   prouve, le Druide mesure et décide, boucle par boucle, dans les quatre valeurs (inconnu, seule, l'équipe, variable). Les sommes d'entiers, le plus grand,
   le plus petit, les images aussi. L'erreur dite est celle du premier tour fautif. `vtx druide PROG.vtx` : chaque boucle, partagée ou non, et pourquoi.*
   *0.955 (27 décembre) : le cube va plus vite. Ce qui ne change pas sort de la boucle ; chaque cube nommé garde sa page ouverte dans une boucle calme ;
   un calcul qui finit par un masque hexadécimal se fait dans un seul registre. vtx se forge avec un tiers de mémoire en moins. Un clic bref ne se perd plus.*
   *0.956 (27 décembre) : Sucellos 1.0 (la boîte à outils des fenêtres) et Ogmios 1.0, refait dessus. La paillasse au premier plan : une case est une
   instruction, chaque geste réécrit le texte. L'atome d'une case dit son rôle ; les combinaisons (idée du créateur) font le rangement : à masse égale, 18
   paragraphes au lieu de 60. Le cube est rangé comme Fischer : arêtes en torque, fil d'or en entrelacs, triskèle ; « existe déjà » quand deux paragraphes font
   la même chose. Le texte porte les mêmes atomes dans sa marge. Des titres gravés, en lettres celtiques, gauloises, en ogham ou en runes. À faire ensuite : la
   même règle de Fischer dans les deux compilateurs.*
   *0.957 (27 décembre) : une variable se lit quand elle a sûrement une valeur (avant, 0 sans un mot) ; une fonction que rien n'appelle est lue aussi ; « sinon 0 == y »
   demande des parenthèses. Un programme en molécules : `vtx formules` (la formule, la masse, la place selon Fischer, la règle même d'Ogmios), `vtx comparer` (deux versions,
   paragraphe par paragraphe, sans les noms ni les blancs).*
   *Le créateur (27 décembre, 10 h 09) : que Gobatix dessine la pièce à modeler par la carte graphique, « comme font les autres logiciels et 3dcoat ».
   0.958 (27 décembre) : le nouveau Gobatix, sur Sucellos. Cinq salles : la Forge, l'Atelier, la Toile, le Chaudron, la Vannerie. La vue vient de la carte
   (Taranis) : un plateau à entrelacs, les ombres, la lueur de la forge ; quand rien ne bouge, l'image se lisse. Dans le langage : `carte_ouverte`, `carte_lit`,
   `carte_ecrit`, `carte_change`, la carte dans une application ; un texte dans l'accolade d'un texte f.*
   *Le créateur (27 décembre) : révolutionner la retopologie, avec des quadrilatères qui se courbent, les quits −1, 0, +1 et variable, l'anticube, les Hex, la science et le
   vivant ; pour les pointes, un axe et des rayons partis du centre #808080, ou des vagues ; « un truc innovant à faire avec les Hex, pas se contenter de petites adaptations » ;
   « 16 pour 16, et en quaternaire ».
   0.959 (27 décembre) : la retopologie vivante, dans la Vannerie. Un tissu de quadrilatères qui suit les formes (des croix qui s'accordent de proche en proche, des vagues qui
   mènent les défauts jusqu'aux pôles, une vague partie du centre pour les pointes), fermé par construction. Et la **peau Hex** : le détail en chiffres, un par point ; coupée
   en seize, une surface a seize fois moins de relief, donc un chiffre hex pour la place et un pour le relief. Mesuré face à QuadriFlow, à nombre de faces égal, sur sept
   objets : moins de pôles, des coins plus droits, aucune arête mal cousue. Et la pièce noire de la 0.958, réparée : sur la carte du créateur, le pilote se
   trompait dans une petite soustraction ; vtx l'écrit autrement, toujours en 64 bits (« Pas de 32 bits. Du 64 »), et Gobatix relit lui-même quelques points de sa carte.*
   *Le créateur (28 décembre) : « revoir, corriger, améliorer les différents aspects de VercinToriX, Ogmios, Gobatix compris, à commencer par le langage lui-même » ; faire
   dessiner les maillages par Taranis et reprendre l'arête courbe ; rendre Ogmios propre et fonctionnel ; un dictionnaire français qui se traduise en anglais et surtout en
   norvégien, par le Druide, sur demande : « le français est la langue de VTX » ; « je ne veux pas de code sensible à la casse ou très peu ».
   0.960 (28 décembre) : la révision depuis la base. **Un seul compilateur évolue**, celui qui est écrit en vtx. On compare et on copie le contenu, non la place ; les
   dictionnaires s'écrivent ; les formes ; les tournures des cahiers ; la casse ne compte plus nulle part ; du C ou du Python collé se dit en vtx. L'arête courbe : huit chiffres hex
   par arête, dépliés par la carte. Ogmios : les cases dans l'ordre du programme, huit débuts sur une feuille vide, la faute dite pendant qu'on écrit, le Druide qui traduit.
   **La suite, décidée le même jour** : `vaut` (toujours vrai), `quand` (au moment où on l'apprend), `les deux` (devant une contradiction, les paragraphes `vrai` et
   `faux` s'ouvrent ensemble) : `docs/vtx-grammaire.md`, section 8.*
   0.961 (28 décembre) : ses trois remarques sur la 0.960. « Le maillage ne se fixe pas sur la pièce » : c'était vrai, même une simple boîte perdait ses coins. Gobatix trouve maintenant
   l'ossature de la pièce avant de tisser, et le tissu s'y tient, comme la coque d'un virus sur ses douze sommets : les arêtes vives tenues passent de 24 à 97 % sur la table, de 76 à 100 sur
   l'engrenage. « Un affichage multiple côte à côte » : `ensemble` ouvre autant de paragraphes que l'on veut, en colonnes. « Comme un module Arduino, sans passe de lecture infinie » : les broches,
   `écoute`, `parle`, `se tait` ; le programme dort et on le réveille (7 ms de calcul en deux secondes, contre un cœur entier). Le dépôt est préparé pour devenir la 0.9.
   0.962 (2 janvier 2027) : « et si on arrête de faire des carrés pour des nids d'abeille ? » Les alvéoles sont une vraie façon de tisser. Ses quatre remarques de la nuit y sont : les contraintes
   des abeilles (les cellules se serrent là où la peau tourne), la régularité et la gravité (des rangs, un même bas), l'angle droit (d'un côté à l'autre les rangs se suivent, tournés de moins d'un
   degré), et l'angle qui est un quit : faux à plat, vrai sur un pli, variable où la peau tourne, inconnu pour un point seul.
   0.963 (2 janvier, matin) : « comme dans 3DCoat, positionner des traits de pliage et construire la retopologie en les incluant ». Les traits de pli et les traits qui serrent ; les alvéoles deviennent
   le choix de départ de la Vannerie. L'essai Windows ne rejoue plus tout ce qui est déjà acquis (« il teste plusieurs fois la même chose ») : il est court ; l'essai complet reste chez Claude.
   0.964 (2 janvier, midi) : « les 4 ou même 16 nombres à la fois ». Le compilateur joue quatre tours d'une boucle à la fois, huit quand un tour attend le précédent, avec l'arrondi des quits et les
   mêmes bits. Seize : essayé dans un prototype, rien de plus que huit (le cœur est déjà plein). Idée du créateur, à essayer ensuite : des nombres qui ne se mélangent pas parce que chacun a sa signature,
   par la place (plusieurs petits entiers dans un mot, séparés par du vide, en hex) ou par les fréquences (les restes par 3, 5, 7…).
7. **Le Druide relié à tout** (décision du 9 décembre, 12 h 17) : il communique avec tous les éléments de vtx et règle
   les paramètres du système et des pilotes. Règles : un seul canal (chaque pièce déclare ses réglages, leurs bornes,
   leur valeur, et lit l'ARN que le Druide écrit au nemeton) ; l'ARN, jamais l'ADN ; chaque changement est une
   hypothèse mesurée, gardée si elle gagne, défaite sinon (plus de preuves pour la carte que pour le processeur) ; il ne
   sort pas des bornes ; un journal dit pourquoi ; il règle ce que vtx contrôle (cœurs, groupes, mémoire de la carte,
   présentation), pas les pilotes de Windows ou de la carte eux-mêmes.
8. **Ogmios en vtx**, aussi bon que l'Ogmios d'origine (la paillasse d'abord).
9. **Les formats figés** : .gob, .toile, cubes sur disque, avec un numéro de version et un contrôle.
10. **La 1.0** : la documentation relue, l'essai complet, la version figée.

Plus tard : Orilac (nommé le 9 décembre pour le moteur de jeu ; depuis le 16 décembre, le son et la musique : le jeu
va à Belenos), l'animation de Gobatix (d'après Blender), le
rendu par Belnap et l'arbre quaternaire (l'adresse d'un point en ADN), le but lointain du SPU spectral (section 2).

### L'ancienne feuille de route (26 novembre 2026, gardée telle quelle)

*Refaite le 26 novembre 2026, avec le créateur (la liste exhaustive de ce qui manquait, et l'ordre).*

1. **0.845 (fait)** : les cubes nommés (Lugus et Dunon, les deux compilateurs) ; le lieu des gènes de Gutuater par
   empreinte (plus par ligne) ; le nemeton, la mémoire des agents qui survit aux paquets ; les documents remis à jour,
   les périmés aux archives ; l'ombre exacte.
2. **0.846** : les rôles redistribués entre le Vergobret, Gutuater et le Druide (une seule synapse, une seule mémoire, une
   seule clé) ; **le Druide qui parle dans Ogmios**, dans la fenêtre des explications (en bas à droite) : ses conseils,
   puis ses potions (le code corrigé proposé, accepté d'un geste).
3. **0.847** : compléter le langage : la valeur sue (une valeur et son état de Belnap, pour tout type) et les services qui
   répondent en quatre valeurs ; `f()[i]` vérifié ; un type de fonction dans un type de fonction ; les espaces de noms
   d'`importer` ; `entier_64` qui compte vraiment en 64 bits (ou retiré).
4. **Belenos** : l'ombre exacte, mais moins chère (une idée du créateur à mûrir : le halo des bords, les fentes de
   Young) ; Gobatix (le modeleur) dans des cubes nommés.
5. **L'autonomie** : les appels au système de Gobannos restent en attente (le filtre du 18 novembre) ; le reste (les
   voies, la matière) peut être traduit.
6. Le but lointain : le SPU spectral (section 2), d'abord sur un banc d'essai à une liaison et des LED adressables.

## 12. Vocabulaire gaulois (hommage, à valider avec un spécialiste)

| Idée | Racine gauloise | Sens | Statut |
|---|---|---|---|
| `principal` | *rīx* | roi | racine attestée (noms en -rix) |
| nom du langage | *uer-* + *cingeto-* + *rīx* | sur- + guerrier, marcheur + roi | forme usuelle de Vercingétorix |
| `pour` | *cingo-* | avancer, marcher | reconstruit |
| quit, 128 bits (`petuar`) | *petru-* | quatre | admise |
| `vrai` / `faux` | *mat* / *anmat* | bon / pas bon | calendrier de Coligny |
| module | *briga* | hauteur fortifiée | attestée |
| mémoire, étages | *nemeton* | sanctuaire | attestée |
| segments 1 à 10 | *cintux, allos, tritios, petuarios, pinpetos, suexos, sextametos, oxtumetos, nametos, decametos* | premier à dixième | comptes de La Graufesenque |
| Gobatix | en référence à un dieu gaulois (peut-être *Gobannos*, le forgeron : à confirmer) | le modeleur | nom choisi |
| SPU-32 | *senos* | vieux, ancien | proposé (25 octobre) |
| SPU-64 | *dunon* | forteresse, enceinte | attesté (Lugdunum, Verdun) ; proposé |
| SPU-128 | *Lugus* | dieu de la lumière et de tous les arts | attesté ; proposé (Lugdunum : Lugus bâti sur Dunon) |
| SPU-256 | *albios* | monde lumineux, blanc | attesté (Albiorix) ; proposé, pour plus tard |
| Ogmios | *Ogmios* | dieu de l'éloquence, qui entraîne les hommes par la langue | attesté (Lucien) ; adopté |
| le moteur graphique | *Belenos* | dieu brillant, de la lumière et du soleil | attesté ; adopté |
| la carte graphique | *Taranis* | dieu du tonnerre, à la roue | attesté ; adopté |
| le traducteur écrit en vtx (les .exe) | *Gobannos* | le dieu forgeron | attesté ; commencé (0.6v) |
| l'étage 0 d'un cube, le code (440/Đ) | le tau gallicum, Đ | la lettre propre à l'écriture gauloise | attestée ; adopté (0.64) |

## 13. Glossaire

- **quit** : chiffre en base 4 (2 bits). **point** : `#RRGGBB`. **point profond** : `#RRRRGGGGBBBBAAAA`.
- **étage** : un des 4 cubes de la mémoire (0 CPU, 1 GPU, 2 partagé, 3 disque). **fréquence** : le numéro d'un cube
  dans un étage. **adresse longue** : étage, fréquence, point.
- **brin** : libre, ADN (fixé), ARN (travail). **épissage** : retrait des introns par le compilateur.
- **accord, mesure, note, segment, cylindre** : la partition des tâches.
- **point fixe** : un compilateur qui se recompile à l'identique.
- **SPU** : le processeur du cube. **SPRAM** : sa RAM spectrale étagée. **MAR** : le registre d'adresse à 8 lasers.
- **étage, dans Lugus** : 0 le code et la pile, 1 les cubes, 2 le travail, 3 le tas, les souvenirs et la provenance
  (dans le SPU rêvé : CPU, GPU, partagé, disque).
- **molécule** : une fonction ou une réaction compilée ; **atome** : une ligne d'une réaction ; **liaison** : une donnée
  qui va d'un atome à un autre ; **vague** : les atomes qui réagissent ensemble.
- **ADN** : le programme rangé pour durer (ses mots, ses témoins, son texte, sa carte). **ARN, ARNc** : une copie de
  travail ; l'ARNc porte tout et se rétrotranscrit en ADN entier. **isoforme** : une façon de lancer l'ARNc (0.66 : rapide, sous
  veille ; les anciens fichiers rapide, sur, memoire, complet se lisent toujours). **intron** : une section que le lecteur garde sans la comprendre. **coiffe** : la signature des mots
  d'un ARN, vérifiée avant de le lancer.
- **signature, ombre, neutrons** : les trois témoins de l'ADN ; **triangulation** : une réparation gardée seulement si
  deux témoins l'appuient.
- **isotope lourd** : une réaction marquée `lourd`, surveillée à l'entrée et à la sortie ; **patrouille, apoptose** : la
  relecture du code pendant qu'il tourne ; l'arrêt plutôt qu'un résultat incertain. **épigénome** : les souvenirs
  appris, gardés dans l'ADN.
- **codon, gène** : trois lectures lues ensemble ; une chaîne de codons. **hex, cube** : les mots écrits à la main de
  l'homme, chacun à sa place ; les mots rangés dans la mémoire en cube.
- **carte, faces, centre** : le contexte de chaque molécule rangé avec le programme (section 1 bis, point 6) ;
  **promesse** : ce que le programmeur promet et que la machine vérifie (point 7).
- **tapis roulant, accordéon, tuile, cylindre** : les techniques de Belenos (section 6 bis).

---

# Annexe : le journal d'origine (versions 0.1 à 0.4)

*Gardé tel quel : la trace de ce qui a été imaginé, mesuré et corrigé, programme après programme, jusqu'au
20 octobre 2026 (puis quelques entrées jusqu'au 31 octobre). La suite est dans `vtx-0-5-autonomie.md` (l'autonomie, le
SPU-64) et dans `vtx-reactions.md` (les réactions, Belenos, la 0.6).*

Carnet vivant : à chaque programme écrit, on note ce qui manquait au langage. Dernière mise à jour : 20 octobre 2026, vtx 0.4 (flottants binary32, entiers de 64 bits, débogueur au niveau du source, partition automatique des tâches) et « Labyrinthe du cube » version 3. Référence complète du langage : `vtx-langage.md`.

### Programmes écrits en vtx

| Programme | Rôle | Mots (0.1 → 0.2) |
|---|---|---|
| `memoire_cube_v2.vtx` | Mémoire associative, plasticité, implants | 1 129 → 799 |
| `spectre_cube.vtx` | Appariement spectral (16 bandes = 4 mots) | 771 → 567 |
| `adn_tu.vtx` | Canal caché par synonymie T/U | 206 → 137 |
| `chariot.vtx` | Contrôleur de chariot (exact, GDOT, arbre), écrit en 0.2 | 441 |

### Fait dans vtx 0.2 (vérifié)

Suite de 26 tests ; les trois programmes de la 0.1 donnent exactement les mêmes sorties et la même mémoire ; l'émulateur JS donne les mêmes résultats que Python sur 150 cas du chariot et 17 programmes de test.

- Étage variable `@(e)[a]` (instructions LDX et STX).
- Opérateurs `&&`, `||`, `!` avec court-circuit, moins unaire.
- Priorité comme en Rust : le bit à bit lie plus fort que les comparaisons.
- Boucle `pour i dans a..b`, `constante N = 5;`, `donnees @2[0] = { ... };` (écrites une seule fois).
- Prélude, inclus seulement s'il est appelé : `abs inf sup min max poids gdotn copier melange`.
- Division par zéro définie (x / 0 = 0xFFFFFFFF, x % 0 = x).
- Commande `profil` : histogramme des instructions, GDOT, accès par étage.
- Compilateur : fonctions inutiles élaguées, conditions en sauts directs : 26 à 33 % de mots en moins, 36 à 44 % d'instructions en moins.

### Reste à faire

1. **Instruction matricielle (faite en 0.2.1 : `gemv`, 27 tests).** Dans le chariot, GDOT ne représente que 0,9 % des instructions de la recherche par similarité (671 par décision). Un moteur de produit scalaire ne sert à rien tant qu'on l'appelle une entrée à la fois : il faut une instruction « matrice × vecteur » qui score toutes les entrées d'un coup.
2. **Recherche approchée par quantification** (seaux de couleurs) : la vraie base de comparaison face à la similarité, plutôt que l'égalité exacte.
3. **Rejet des inconnus** : un tag jamais vu doit être refusé. La similarité répond toujours ; il faut un seuil de confiance.
4. Entiers signés natifs (aujourd'hui seulement `abs`, `inf`, `sup` dans le prélude).
5. Tableaux et structures.
6. Messages d'erreur avec colonne.
7. Port Rust : `vtx.rs` n'a jamais été compilé et n'a pas la 0.2. `vtx.py` reste la référence.
8. DMA matérielle (remplacée par `copier` du prélude).
9. Argmax matériel (le gagnant, ou les k meilleurs) : il reste 35 instructions par entrée une fois le produit scalaire déporté, ce qui plafonne le gain.
10. Clés multi-mots dans le format du cube pour les grandes bibliothèques.
12. Centrage et index par la moyenne : faits (voir résultats). Reste à tester sur des bibliothèques structurées (moyennes proches), avec maintenance de l'ordre trié lors des ajouts et de la plasticité.
13. Effacements T/U avec décodage d'effacements (non testé).
11. Test du moteur bruité : fait (`test_moteur_bruite.py`). Recherche en deux étages testée (`test_deux_etages.py`) : elle ne sauve rien sous 35 dB (k = 16 donne 6 à 44 % à 25 et 30 dB) ; à 35 dB et k = 64, 84 à 97,5 %. Reste à tester le moteur bruité sur les vrais cas (chariot, spectres).

### Vocabulaire actuel (vtx 0.2 avec gemv)

- **Mots-clés (12)** : `fonction soit si sinon tantque retour constante pour dans donnees arrêter continuer`.
- **Fonctions intégrées (8)** : `sortie entrée min4 max4 addm4 cmp3 gdot gemv`.
- **Prélude (9, inclus seulement s'ils sont appelés)** : `abs inf sup min max poids gdotn copier melange`.
- **Opérateurs** : `+ - * / % << >> <<q >>q & | ^ ~ ! && || == != < <= > >=`, moins unaire, plage `a..b`.
- **Accès au cube** : champs `.r .v .b .a`, quit `.q(i)`, mémoire `@e[a]` (étage littéral) et `@(e)[a]` (étage variable).
- **Littéraux** : décimal, `0x` hexadécimal, `0q` base 4, `#RRGGBB` (alpha 0), `#RRGGBBAA`, séparateur `_`.
- **Trois types** (0.4) : `entier` (mot de 32 bits non signé, par défaut), `flottant` (binary32), `long` (64 bits signé). Quatre étages mémoire, adresses sur 24 bits ; l'étage 0 contient aussi le code et la pile.
- **Commandes** : `run`, `profil`, `compile`, `asm`, `test`.

### Vocabulaire à adapter ou augmenter (propositions, à valider)

1. ~~Contrôle de boucle~~ **fait** : `arrêter` et `continuer`.
2. ~~Alias lisibles~~ **fait** : `et`, `ou`, `non` pour `&&`, `||`, `!` ; constantes `vrai` et `faux`.
3. **Types** : `entier`, `flottant`, `long` **faits** (0.4) ; restent `signé`, `couleur` (mot RGBA), `quit`, `octet`.
4. **Verbes propres au cube** : `centrer(mot)`, `moyenne(mot)`, `distance2(a, b)`, `interpoler(a, b, c, d, u, v)` ; pour la recherche `pivot`, `cellule`, `sonde`, `attention` (alias de `poids`).
5. ~~Étages nommés~~ **fait** : `CPU`, `GPU`, `PARTAGE`, `DISQUE` (`@PARTAGE[3]`).
6. ~~Accents et outils~~ **fait** : `entree` pour `entrée`, `données` pour `donnees`, `arreter` pour `arrêter`.
7. **Structure du programme** : `module` et `importer` pour ranger les programmes (aujourd'hui un seul fichier).
8. ~~Littéraux ADN~~ **fait** : `adn"ACGT"` (A = 0, C = 1, G = 2, T = U = 3, 16 lettres au plus, la première est la plus forte).

### Limites connues (liste honnête, il y en a encore trop)

- Flottants binary32 et longs de 64 bits depuis la 0.4 ; pas de flottants de 64 bits ; le signe des entiers passe par les opérateurs `.< .<= .> .>= ./ .% .>>`.
- Pas de chaînes ni de tableaux à plusieurs dimensions ; les tableaux et structures n'ont pas de contrôle d'indice à l'exécution (seulement pour un indice constant).
- Boucle `pour` croissante seulement (pas positif avec `par`) ; borne réévaluée à chaque tour.
- Code limité à 65 536 mots (saut sur 16 bits), les données en segment n'y comptent plus ; au plus 127 variables locales ; une seule valeur de retour.
- Erreurs avec numéro de ligne seulement, pas de colonne, pas d'avertissements (variable inutilisée, code mort).
- Une définition de l'utilisateur remplace en silence une fonction du prélude de même nom.
- Compilateur simple : trois registres de travail, beaucoup de PUSH et POP, environ 7 mots par ligne.
- `gemv` ne travaille que sur l'étage 2 ; `DMA` n'est pas implémentée ; les données `donnees` réservent la dernière adresse de l'étage 3.
- Écrire dans l'étage 0 peut écraser le code ou la pile.
- `vtx.rs` n'a jamais été compilé et n'a pas la 0.2 ; l'émulateur JS n'a pas `gemv`.
- Débogueur au niveau du source depuis la 0.4 ; pas encore de points d'arrêt conditionnels ni de surveillance de la mémoire.

### Documents à mettre à jour

- **Syntaxe vtx publiée en v0.1** : priorité des opérateurs, `pour`, `constante`, `donnees`, étage variable, `&&`, `||`, `!`, prélude, `gemv`.
- **Spécification du SPU (v0.4)** : instructions `LDX`, `STX`, `GEMV`, division par zéro définie, nouvelle priorité, cache RGBA, centrage et index.
- **Protocole du banc d'essai** : ajouter le moteur bruité, la relecture sélective et le sonar.

### Critères de la mise à niveau complète (à fixer avant le test différentiel)

1. Grammaire et vocabulaire gelés dans la syntaxe vtx mise à jour.
2. Tous les programmes de ce carnet compilent et donnent les mêmes sorties que leur référence numpy ou Python.
3. Test différentiel : au moins 1 000 programmes aléatoires, compilés avec et sans élagage ni sauts directs, sorties identiques. **Fait** : 1 000 programmes, 0 écart entre l'oracle, le compilé optimisé et le compilé simple.
4. Équivalence des machines : le même code machine donne les mêmes sorties sur Python et sur JS (et sur Rust après compilation chez l'utilisateur). **Python contre JS fait** : 400 programmes, 0 écart sur les sorties, le nombre d'instructions et la mémoire ; Rust à faire.
5. Charge réelle : la grille de hachage écrite en vtx retrouve le même souvenir que numpy sur toutes les requêtes.
6. Budgets de régression : taille et nombre d'instructions des programmes existants pas pires de plus de 5 %.
7. Chaque erreur de compilation prévue donne un message en français avec la ligne. **Fait** : message plus extrait de la ligne fautive (pas de colonne).

### Résultats à retenir

- **Test d'échelle** (`test_echelle.py`, données en mots hex) : le gain vient de la longueur des vecteurs, pas du nombre de souvenirs. Limite d'Amdahl avec argmax numérique : 2,5 fois (clé de 4 octets), 4,9 fois (16 octets), 14,5 fois (64 octets). GDOT seul ne fait gagner que 1,7 à 3 fois sur du code scalaire.
- Une clé d'un seul mot RGBA ne tient pas au-delà d'environ 64 souvenirs à 25 dB (98 %) ; à 4 096 souvenirs il en reste 35 %. Des clés de 16 octets tiennent 4 096 souvenirs dès 20 dB.
- Conversion maximale tolérable par score (en instructions du SPU) : 52, 136 et 471 pour 4, 16 et 64 octets. Ce sont des seuils à comparer à de vrais coûts, pas des mesures.

- Spectres : la distance minimale en entiers égale des classifieurs entraînés dès 15 dB (scène synthétique).
- Canal caché T/U : +12,3 % de capacité mesurée, mais −2,5 dB de marge si U est voisin de T sur le même axe.
- LOD : l'erreur géométrique est bornée (environ 5 fois moins de triangles à 0,5 px) ; l'ombrage par sommet limite, d'où l'ombrage par pixel.
- Chariot : la similarité réussit 100 % des tours sûrs dès 25 dB contre 67 % pour l'arbre à seuils, mais coûte 671 instructions par décision contre 96. L'égalité exacte échoue partout dès que l'éclairage varie.

- **Moteur bruité** (requête à 20 dB, bibliothèque aléatoire) : pour garder 95 % de la précision d'un moteur parfait, il faut environ 50 dB de rapport signal/bruit et un convertisseur de 6 bits avec des clés de 16 octets (jusqu'à 4 096 souvenirs), environ 40 dB et 5 bits avec 64 octets. Avec une clé de 4 octets, aucun moteur ne suffit à grande échelle.

- **Test décisif** (`test_decisif.py`, moteur bruité sur les vrais cas, lecture à 25 dB) : le centrage sur la diagonale grise (le moteur traite les vecteurs centrés, le numérique ajoute le terme exact D·(écart de moyenne)²) vaut environ 12 dB de précision de moteur, sans rien perdre. Chariot : brut 56 % à 25 dB, centré + 2 candidats vérifiés 99,9 %. Spectres : 39 % brut, 83,5 % centré + 2 candidats à 25 dB ; 98 % à 35 dB.
- **Hamming (21,18) sur 4 symboles** : utile seulement à faible taux d'erreur de mémoire (jusqu'à 2 % par quit) ; à 8 % il aggrave. Le gain de précision de recherche est petit (au plus 1,6 point) car la similarité tolère déjà une erreur isolée.

- **Région d'incertitude** (`test_position.py`) : le bruit dessine une boule autour de la lecture, pas un triangle. Nombre moyen d'autres entrées dans la boule à 95 % (M = 4 096, 20 dB) : 180 avec 4 octets, 0,02 avec 16 octets. C'est le critère de réussite de la recherche.
- **Index par la moyenne** : garde 58 % de la bibliothèque à 20 dB, 20 % à 30 dB, 6 % à 40 dB, sans perte de précision. Il n'élague bien qu'à fort rapport signal/bruit.
- **Décodage souple contre Hamming dur** (code (5,3) sur 4 symboles) : environ 2 dB de gain (erreur par bloc 0,76 % contre 4,42 % à 20 dB), mais le code coûte 40 % de débit : il ne rapporte du débit net qu'en dessous d'environ 17 dB.

- **Centrage et index en vtx** (`test_centrage.py`, M = 1 024, résultats identiques au calcul numpy dans 240 exécutions sur 240) : le centrage coûte 51 instructions par entrée contre 35 (+46 %) et 714 instructions fixes par requête (clé de 16 octets). L'index par la moyenne ramène le balayage à 7 instructions par entrée à 30 dB (fenêtre de 19 à 23 %) et 3 à 4 à 40 dB (6 à 8 %) : gain de 4 à 5 fois à 30 dB, 10 à 12 fois à 40 dB sur le programme brut. Index + centrage : 2,5 à 3,4 fois à 30 dB, 6 à 9 fois à 40 dB.

- **Index sur bibliothèques structurées** (`test_bibliotheques.py`, 4 096 entrées de 16 octets, rappel au moins 99 %) : l'index par la diagonale grise n'est pas compétitif. Part balayée à 30 dB : 21 % (aléatoire), 26 % (64 classes), 100 % (luminosité égale : il s'effondre), 12 % (spectres lisses). IVF à 64 groupes balaie 3 à 5 % partout ; PC1 (droite choisie dans les données) 10 à 20 %. Le critère « 2 à 4 fois supérieur » n'est pas atteint par l'index ; le centrage reste la correction de point zéro habituelle des calculs entiers quantifiés.
- Piste suivante : index par préfixe de code de Morton (les premiers quits de chaque voie), sans apprentissage, face à IVF.

- **Lectures répétées et élimination séquentielle** (`test_sequentiel.py`, moteur centré, 4 096 entrées de 16 octets, bruit indépendant entre lectures : hypothèse) : à 25 dB de moteur, une lecture donne 31,5 %, 16 lectures de tout 99 % (coût 16), l'élimination séquentielle avec marge z = 3 donne 99,5 % pour un coût de 1,33 lecture par entrée. À 30 dB : 100 % pour 1,04. À 20 dB : 98,5 % pour 2,45 (z = 3). La marge qui dépend de la « température » z fait gagner environ 12 fois sur la moyenne fixe. Un défaut fixe du moteur ne se moyenne pas : à vérifier.

- **Sonar par pivots** (`test_sonar.py`, inégalité triangulaire, anneaux de rayon 3,5·σ, rappel au moins 99 %) : il ne reste que 0,02 à 0,7 % de candidats à calculer, contre 3 à 5 % pour IVF, mais les comparaisons d'anneaux dominent : coût équivalent 5,6 à 16,5 % à 30 dB (IVF 3 à 5 %), 1,7 à 4,3 % à 40 dB (IVF 3 à 5 %). Il ne gagne nettement que sur les spectres lisses à 40 dB. Le poids d'une comparaison (0,3 calcul) est une hypothèse. Piste : grille de hachage sur les distances aux pivots pour supprimer les passes de comparaison (non testé).

- **Grille de hachage sur les distances aux pivots** (`test_grille.py`, rappel 100 % partout, 4 à 6 pivots) : coût équivalent 1,5 à 2,1 % à 30 dB sur trois bibliothèques sur quatre (IVF 4,7 à 5,3 %, soit 2,2 à 3,5 fois moins), 4,0 % sur les 64 classes serrées (IVF 3,1 %) ; à 40 dB 0,3 à 0,7 % (IVF 3,1 à 5,3 %, soit 4 à 18 fois moins). Première méthode à atteindre le seuil de 2 à 4 fois face à une méthode classique. Limites : table sans collisions de hachage, coût de lecture de cellule supposé à 0,3 calcul, bruit connu, IVF non optimisé, pas de comparaison avec HNSW, maintenance de la table à l'insertion non comptée.

- **Test différentiel** (`test_differentiel.py`) : 1 000 programmes aléatoires, 0 écart. Taille moyenne 915 mots sans optimisation, 494 avec (46 % en moins), instructions 2 808 contre 1 999 (29 % en moins). Le premier passage montrait 143 « écarts » : c'étaient des erreurs du générateur (variables de boucle hors de portée dans les `tantque`), corrigées ; aucun écart du compilateur. Lacunes : les expressions générées sont entièrement parenthésées, donc la table de priorités n'est testée que par les tests unitaires ; l'oracle et le compilateur partagent le même analyseur syntaxique ; ne sont pas couverts `entrée`, `constante`, `donnees`, `gemv`, la récursion.

### Protocoles

- [x] Reconnaissance (spectres) · canal caché T/U · chariot d'usine.
- [ ] Stabilité du LOD : niveaux par puissances de 2, échantillons emboîtés, seuil d'erreur.
- [ ] Test d'efficacité : voir la réponse du dernier échange (coût selon la taille, rejet des inconnus, comparaison à précision égale).

### Mise à niveau 0.2.2 : ce qui est fait (vérifié)

- Nouveautés : `arrêter`, `continuer`, alias `et ou non vrai faux`, étages nommés, alias `entree`, `données`, `arreter`, extrait de la ligne fautive dans les erreurs, option `optim=False` du compilateur.
- 31 tests du langage sur 31.
- **Priorités sans parenthèses** (`test_priorites.py`) : 3 000 expressions, les 20 opérateurs binaires couverts, 0 écart face à un évaluateur indépendant.
- **Budgets** (`test_budgets.py`, `budgets.json`) : mots et instructions des programmes de référence tenus ; le code machine de 304 programmes est identique avant et après le correctif.
- **Différentiel** : 1 000 programmes, 0 écart.
- **Équivalence des machines** : Python, JS (400 programmes) et **Java** (`Vtx.java`, 425 programmes : 400 aléatoires, 21 tests du langage, 4 programmes réels) donnent les mêmes sorties, le même nombre d'instructions et la même mémoire.
- **Corpus de conformité** : `corpus_conformite.txt` (programmes et entrées) et `corpus_attendu.txt` (résultats attendus : instructions|sorties|mémoire des étages 1 à 3). Toute nouvelle machine (Rust, Java, autre) doit reproduire ce fichier ligne à ligne.

### Mise à niveau : ce qui reste

1. Grille de hachage écrite en vtx et comparée à numpy.
2. Port du compilateur en Java ; émulateur Rust **fait** (`vtx-rs/`, vtx 0.4) ; compilateur et traducteur natif en Rust à faire.
3. Entiers signés natifs, tableaux, structures, chaînes, modules et importations.
4. Colonne dans les erreurs, avertissements (variable inutilisée, code mort), débogueur et trace.
5. Le test différentiel ne génère pas encore `entrée`, `constante`, `donnees`, `gemv`, la récursion, `arrêter` et `continuer`.

### Alias gaulois (hommage, à valider avec un spécialiste)

Le gaulois est attesté de façon fragmentaire ; aucun mot d'informatique n'existe : ce sont des néologismes bâtis sur des racines connues. Références à consulter : le dictionnaire de la langue gauloise de Xavier Delamarre, les inscriptions et le calendrier de Coligny.

| Idée | Racine gauloise | Sens | Statut |
|---|---|---|---|
| `principal` | *rīx* | roi | racine attestée (noms en -rix) |
| nom du langage | *uer-* + *cingeto-* + *rīx* | sur- + guerrier, marcheur + roi | forme usuelle du nom de Vercingétorix |
| `pour` (boucle qui avance) | *cingo-* | avancer, marcher | racine reconstruite, forme verbale proposée |
| quit (chiffre à quatre valeurs) | *petru-* | quatre (cf. Petrucores, « les quatre armées ») | racine admise |
| `vrai` / `faux` | *mat* / *anmat* | bon / pas bon | abréviations du calendrier de Coligny |
| module, ensemble de fonctions | *briga* | hauteur fortifiée | racine attestée (toponymes) |
| mémoire, étages | *nemeton* | sanctuaire, bois sacré | racine attestée |
| 1, 2, 3 d'un quit | *oino-*, *dau-*, *tri-* | un, deux, trois | racines admises ; le zéro n'existe pas |

### IA sur le cube (`test_ia_vtx.py`)

- **Réseau 64 -> 24 -> 10** sur les chiffres manuscrits (540 images de test), poids en octets signés rangés en mots hex (octet + 128, point zéro corrigé en numérique), une couche = un `gemv`, ReLU et requantification en vtx. Précision : flottant 96,5 %, entier 8 bits 96,7 %, vtx 96,7 % (540 images sur 540 identiques au calcul entier numpy).
- **Instructions par inférence** : scalaire 45 912, GDOT 18 384, `gemv` 2 932 (15,7 fois moins que le scalaire, 6,3 fois moins que GDOT ; 84 % du travail est déportable).
- **Bruit du moteur** : mesuré sous la pleine échelle théorique, il faut 50 dB (non signé 85,7 %, signé 94,3 %) ; mesuré sous la valeur efficace du signal (couche 1 : 56,841, couche 2 : 12,480), les résultats sont dans le tableau ci-dessous.
  - bruit 5 dB sous le signal : 63.9 %
  - bruit 10 dB sous le signal : 85.8 %
  - bruit 15 dB sous le signal : 94.5 %
  - bruit 20 dB sous le signal : 95.9 %
  - bruit 25 dB sous le signal : 96.3 %
  - bruit 30 dB sous le signal : 96.4 %
- **Test à faire : l'IA comme programmeuse** : 30 tâches vtx avec tests cachés, la spécification et le prélude en contexte, taux de réussite du premier essai, erreurs de compilation, comparaison avec et sans exemples ; à rejouer avec plusieurs modèles.

### Jeu de type Doom sur le cube (`rayons_vtx.py`, `rayons.vtx`, `rayons-demo.png`)

- **Preuve de concept faite** : moteur de rendu par lancer de rayons sur grille écrit en vtx (17 443 mots dont les tables), image de 128 × 64 mots RGBA dans l'étage 2, murs de quatre couleurs, brouillard de distance, plafond et sol en dégradé. 570 000 à 800 000 instructions par image (environ 700 000 en moyenne).
- **Contournements du langage** : pas d'entiers signés (tables sinus et cosinus décalées de 256), pas de tableaux (adresses à la main), `donnees` pour les tables de 1 024 valeurs.
- **À faire** : textures en patches à 4 coins, commandes configurables, portes, clés et interrupteurs, ennemis (états, vue par le même lanceur de rayons, plus court chemin), tests de qualité (images de référence, budgets d'instructions par image, équivalence Python, JS et Java, rejeu de parties scriptées).
- **Limites** : un jeu « à la Doom » avec des contenus originaux (les graphismes, niveaux et le nom Doom appartiennent à id Software) ; pas de son ; pas de test de ressenti ; l'émulateur Python est trop lent pour le temps réel (une page avec un émulateur JS à tableaux typés est le jalon suivant).

### vtx 0.3 : limites levées (vérifié)

Tout reste du quaternaire sur le cube : aucune instruction nouvelle dans le SPU, le mot reste de 16 quits (4 voies RGBA), les nouveautés se compilent vers les instructions existantes.

- **Données en segment** : `donnees` est rangé après le code et copié en assembleur (6 instructions par donnée). `rayons.vtx` passe de 17 443 à 2 867 mots (84 % en moins) avec une image identique ; `chariot.vtx` de 441 à 378 mots ; coût d'initialisation de 4 instructions de plus par bloc de données.
- **Signés** : `.<`, `.<=`, `.>`, `.>=` (comparaison par bascule du bit de signe), `./`, `.%` (division et reste, signe du dividende), `.>>` (décalage arithmétique), prélude `signe`.
- **Tableaux et structures** : `structure Point { x; y; }`, `tableau pts[4] de Point @PARTAGE[100];`, `pts[i].x`, `v[i]` ; indice constant hors du tableau refusé à la compilation.
- **Pas de boucle** : `pour i dans 0..10 par 3`.
- **Importation** : `importer "fichier.vtx";` insère le fichier une seule fois ; les numéros de ligne d'erreur se rapportent au texte assemblé.
- **Vérifications** : 41 tests du langage sur 41 ; différentiel 1 000 programmes, 0 écart ; priorités 3 000 expressions, 0 écart ; chariot, spectres et mémoire : mêmes sorties et même mémoire qu'avant ; corpus de conformité de 431 programmes (dont le jeu) rejoué sur Java, 0 écart ; budgets enregistrés à nouveau (chariot mode 2 : 210 à 222 instructions, initialisation comprise). La sauvegarde de la 0.2.2 ayant été perdue, la référence « avant » reconstitue l'ancienne initialisation des données.
- **Pas relancé** : l'émulateur JS (mêmes instructions, mais non rejoué sur le nouveau corpus).

### Bibliothèque du cube et couche ADN (`bibliotheque/`)

- **Contenu** : `cube.vtx` (voie, poser_voie, gris, ecart, distance2, melanger, centrer), `adn.vtx` (adn_voie, adn_porte, adn_ecrire, adn_appliquer et les constantes ADN_A, ADN_G, ADN_C, ADN_T, ADN_U), `essai.vtx` et `test_bibliotheque.py`. Utilisation : `importer "bibliotheque/cube.vtx";`.
- **Vérifié** : 300 paires de mots, 3 900 valeurs comparées à une référence Python, 0 écart ; 1 769 instructions par paire pour les 13 fonctions.
- **Convention (version biologique, à valider)** : la position est la valeur hexadécimale RRGGBB, le traitement est porté par l'alpha. Voies : A = rouge, G = vert, C = bleu. État tout ou rien : T = 1 = ADN, mémoire passive ; U = 0 = ARN, copie de travail active. Alpha : quit A3 = étage et quit A2 = type (inchangés), quit A1 = lettre de la voie (A = 1, G = 2, C = 3, 0 = aucune), bit 0 = état.
- **Traitement** : seul un ARN (U = 0) est traité, `adn_appliquer(m, x)` remplace la voie désignée par x ; un ADN (T = 1) est rendu inchangé. `transcrire` (T devient U) fait la copie de travail, `retrotranscrire` (U devient T) écrit en mémoire, `adn_executer` applique une mémoire sur une copie en la laissant intacte. Test : 300 paires, 4 800 valeurs, 0 écart.
- **Limites** : les noms sont une convention sans contenu biologique ; le descripteur ne compte que 7 états (3 voies, ouvert ou fermé, plus aucune) : c'est une couche de sélection et de prédication, le code d'opération reste dans le mot d'instruction.

### Pistes biologiques et physiques (idées, non implémentées)

- **Complémentarité** : en biologie A s'apparie à T (ou U) et G à C ; avec l'ordre A, C, G, T codés 0, 1, 2, 3, le complément est 3 moins la valeur. Un « double brin » (un mot et son complément) donnerait une détection d'erreur, comme la réparation de l'ADN.
- **Valeur d'une base** : la lettre choisit la voie, la valeur de la voie en est l'intensité. Ancrage physique possible : fréquence de référence par voie, longueurs d'onde des primaires CIE (700 nm = 428 THz, 546,1 nm = 549 THz, 435,8 nm = 688 THz), angle de teinte en degrés calculé à partir de RVB, loi de Beer-Lambert pour relier l'intensité à une absorbance.
- **Écriture de mémoires ADN** : un littéral du type `adn"ACGT..."` (lettres vers quits) rendrait la saisie de mémoires directe en hexadécimal.

### Jeu : ennemis à double brin (`jeu/`)

- **Contenu** : `ennemis.vtx` (module), `essai_tic.vtx` et `simulation.vtx` (programmes d'essai), `carte.vtx` (générée), `test_ennemis.py`. Ennemis = mots `#RRGGBBAA` (R colonne, V ligne, alpha = ADN), parcours en largeur pour le chemin, quatre ennemis, grille 16 × 16 avec boucle autour d'un bloc central.
- **Double brin = hypothèse** : l'ADN (T = 1) est l'état validé, l'ARN (U = 0) reçoit le déplacement hypothétique ; les conflits se résolvent par numéro (le plus petit l'emporte, les autres reviennent en arrière) ; la rétrotranscription valide.
- **Vérifié** : le vtx donne les mêmes résultats que la référence Python sur 80 tours sur 80 (deux modes) et 4 simulations complètes sur 4.
- **Coût** : 45 357 instructions par tour avec le double brin, 32 529 avec la mise à jour sur place (39 % de plus), pour une mémoire doublée.
- **Ordre de mise à jour** : sur 2 000 scénarios d'ennemis groupés, 48,5 % des résultats dépendent de l'ordre avec la mise à jour sur place, 0 % avec le double brin (20 scénarios sur 20 à résultat unique rejoués en vtx).
- **Anticipation (valeur prévue k tours plus loin, extrapolation linéaire)** : avec quatre ennemis proches, elle ne gagne rien (poursuite directe 6,7 tours, anticipation 9,1 à 12,0). Avec un seul ennemi à vitesse égale : directe 24,2 tours, k = 8 : 20,3, k = 2 : 28,6, k = 4 : 25,3. Avec un ennemi deux fois plus lent : directe 91,5 % de captures en 62,8 tours, k = 8 : 99,4 % en 42,4 tours, k = 4 : 80,7 % ; résultat peu régulier selon k.
- **À faire** : affichage des ennemis (sprites) dans le moteur de rendu, commandes, puzzles (portes, clés), page jouable avec émulateur JS.

### Hypothèses dans le langage (vtx 0.3)

- **Syntaxe** : `hypothèse { ... annuler; ... valider; ... }` (alias `hypothese`). Les écritures mémoire écrites dans le bloc sont journalisées ; `annuler;` les défait et sort du bloc, `valider;` (ou la fin du bloc) les garde. Les blocs s'imbriquent : une validation interne reste annulable par le bloc extérieur.
- **Réalisation** : le bloc devient une boucle à un tour, avec un journal d'annulation dans l'étage 3 (à partir de l'adresse 15 728 640, compteurs en 16 777 200 et 16 777 201). Aucune instruction nouvelle : les machines Python, Java et JS sont inchangées.
- **Règles** : seules les écritures écrites dans le bloc sont annulables (pas celles faites par les fonctions appelées) ; les variables locales ne sont pas défaites ; `retour`, `arrêter`, `continuer` ne peuvent pas sortir d'une hypothèse ; `annuler` et `valider` doivent être directement dans le bloc, hors boucle ; écriture dans l'étage 0 refusée.
- **Vérifié** : 50 tests du langage sur 50 ; différentiel 1 000 programmes, priorités 3 000 expressions, bibliothèque, ennemis et budgets sans régression.

### Jeu : puzzle clés et portes (`jeu/puzzle.vtx`, `jeu/test_puzzle.py`)

- Solveur en retour arrière écrit en vtx : chaque pas est une hypothèse, validée si elle mène à la sortie, annulée sinon ; la mémoire des cases explorées est écrite hors hypothèse.
- **Vérifié** sur 80 niveaux 8 x 8 aléatoires : solubilité identique à un parcours en largeur Python dans 80 cas sur 80 (63 résolus, 17 insolubles) ; les 63 chemins rendus sont valides ; 48 sont plus longs que le minimum (surplus moyen 9,3 pas) ; sur les 17 niveaux insolubles, le chemin est entièrement annulé (mémoire revenue à zéro) ; 12 188 instructions par niveau en moyenne, 78 581 au maximum.

### Jeu : sprites d'ennemis en ADN (`jeu/rendu.vtx`, `jeu/jeu.vtx`, `jeu/jeu_demo.py`, `jeu-demo.png`)

- **Contenu** : projection plane des murs (table des angles), tampon de profondeur par colonne, sprites 8 × 8 écrits en ADN (A transparent, C, G, T trois couleurs : 4 mots pour 64 pixels), projection signée des ennemis, ombrage par la distance.
- **Vérifié** : sur la pose de départ, deux ennemis visibles sont à la colonne attendue (64,0 contre 64,0 ; 104,7 contre 103,5) ; deux autres sont masqués par un pilier et par le bloc central, comme attendu. L'image est contrôlée à l'œil, pas contre un moteur de référence.
- **Coût** : 720 000 à 910 000 instructions par image (128 × 64), dont environ 16 000 pour quatre sprites.
- **Pas une accélération** : l'écriture ADN compacte et rend lisibles les données ; la vitesse viendra d'un lancer de rayons par grille (DDA) et d'un meilleur code compilé.

### Idée du son : notes superposées (`test_son.py`)

- Une note = une fréquence propre ; une valeur de 0 à 255 module son amplitude ; la composition est la somme ; on lit une note par corrélation. Notes orthogonales : 100 % de lectures à ±4 niveaux jusqu'à 1 024 notes sur 8 192 échantillons, même avec un convertisseur de 8 bits et 20 dB de bruit (gain de traitement de la fenêtre), facteur de crête 2,3 à 4 avec phases aléatoires.
- **Fragilité** : le défaut d'accord. À 64 notes et 12 bits, un désaccord de 0,02 période donne 91 à 95 %, de 0,1 période 25 à 36 %.
- **Limites** : capacité bornée par le produit durée × bande ; lecture d'une note = corrélation sur toute la fenêtre. C'est le multiplexage en longueur d'onde déjà prévu (huit lasers = huit notes), pas un gain gratuit.

### Optimisation du rendu, débogueur et arithmétique 64 bits (vtx 0.3)

- **Rendu** : lancer de rayons par grille (DDA) au lieu de la marche pas à pas, remplissage des colonnes par tables de plafond et de sol, ombrage des murs selon la face. 242 000 à 346 000 instructions par image de 128 × 64 contre 722 000 à 909 000 avant : environ 3 fois moins. Distances de mur comparées à un lancer de rayons en virgule flottante : erreur moyenne 3,5 unités de 1/256 de case, maximale 9,9 ; 83 colonnes sur 128 à moins de 4 unités. Les tables trigonométriques arrondies expliquent l'écart.
- **Sprites** : alphabet A, C, G = trois couleurs, T ou U = statut transparent. Un ennemi à l'état ARN (hypothèse) est dessiné en fantôme, un ADN (validé) est plein : la vue `mode 4` montre les positions validées et les déplacements hypothétiques avant validation. Le tour est découpé en trois phases (`hypotheses`, `resoudre`, `valider_tout`).
- **Débogueur** : `python3 vtx.py trace prog.vtx [entrées] [--de N] [--max N] [--arret ADRESSE] [--regs]` : une ligne par instruction (pas, adresse, mot, nom, opérandes), registres et drapeaux, arrêt avec état à une adresse.
- **64 bits et virgule fixe** (`bibliotheque/fixe.vtx`, `test_fixe.py`) : `mulhi`, `mul64`, `add64`, `sub64`, `fx_mul` (16.16 signé, arrondi vers le bas comme le décalage arithmétique de C) et `fx_div` (arrondie vers zéro, saturée). 669 paires dont les bords, 6 021 valeurs, 0 écart ; 846 instructions pour les neuf opérations. Le moteur de Doom d'origine utilisait cette virgule fixe 16.16, pas de flottants.
- **Priorités du langage** : flottants (bibliothèque logicielle binary32 d'abord), type 64 bits dans le compilateur (aujourd'hui par paires de mots), débogueur interactif (pas à pas, points d'arrêt sur lignes, lecture de la mémoire).

### Jeu : commandes configurables (`jeu/commandes.vtx`, `jeu/test_commandes.py`)

- Table touche -> action (avancer, reculer, pas de côté, tourner), remappage en cours de partie, déplacement en entiers signés avec collisions glissantes (le joueur est un carré de 80 unités de côté).
- **Vérifié** : 30 parties scriptées de 400 événements (touches et remappages), trajectoires identiques à la référence Python dans 30 cas sur 30 ; invariant « le joueur ne touche aucun mur » vérifié à chaque pas : 0 violation sur 12 000 positions ; 262 instructions par événement.

### Idée musicale clarifiée (à prototyper)

- Une note = une fréquence signature = une tâche ; un accord = des tâches en parallèle ; la mélodie = l'ordre ; la durée = la vitesse variable de la tâche ; la mesure = une barrière de synchronisation (modèle BSP) ; le silence = une attente.
- Une partition est un diagramme de Gantt (piano roll). Matériel : multiplexage en longueur d'onde ; la bande C (1 530 à 1 565 nm, soit 4,38 THz) compte environ 88 canaux à 50 GHz de pas. Les intervalles musicaux (octave = double fréquence) n'existent pas physiquement sur cette grille linéaire : les notes servent d'identifiants, pas d'harmonie. A4 multiplié par 2^40 donne environ 484 THz, soit 620 nm : une convention de correspondance, pas une physique.
- **Test à faire** : interpréteur de partitions en vtx, tâches de durées aléatoires, barrières aux mesures, vérification des contraintes d'ordre et du temps total.

### Jeu 2 : « Labyrinthe du cube » (`jeu2/`, `labyrinthe-du-cube.html`)

- **Niveau en valeurs du cube** (`generer_niveau.py`, `donnees_niveau.vtx`) : 16 mots ADN pour le terrain (A vide, C brique, G pierre, T porte A) ; objets en mots `#CCLLTTEE` (colonne, ligne, type, alpha ADN : T présent, U pris) : clés A et B, porte B, sortie, départs des ennemis et du joueur.
- **Monde** (`monde.vtx`) : chargement du niveau, collisions glissantes, clés, portes, sortie, commandes configurables. 220 parties scriptées de 70 touches identiques à la référence Python (220 sur 220) ; 1 713 instructions par touche.
- **Rendu** (`rendu2.vtx`) : 256 × 128, lancer de rayons par grille, murs texturés en ADN (16 × 16), sol et plafond par tables, sprites 16 × 16 triés par distance, ennemis interpolés entre deux tours. 1,2 à 1,7 million d'instructions par image ; 7,7 à 8,6 ms par image sur l'émulateur JS (Node), soit environ 60 images par seconde sur ordinateur (non mesuré sur téléphone).
- **Animation par le cube** (`animation.vtx`, `test_animation.py`, `animation-ennemi.png`) : six parties du corps en ADN, quatre poses clés par coordonnée rangées dans un seul mot (une voie par pose), interpolation par un GDOT contre un mot de poids, trois comportements (garde, marche, attaque). 192 sprites sur 192 identiques à la référence Python ; 13 043 instructions par sprite.
- **Comportement par la mémoire associative et courbe de gris** (`courbe-gris.png`) : l'état de l'ennemi (vitesse, proximité, alerte) est comparé aux trois clés par GDOT (367 instructions par décision). Précision 99,2 % à 30 niveaux de bruit, 88,7 % à 70. La confiance est bien calibrée : à 70 niveaux, 58 % de bonnes décisions sous 50 % de confiance contre 99,5 % au-dessus de 90 %. Le comportement proposé reste une hypothèse (ARN) et n'est inscrit dans l'ADN (voie bleue du mot) qu'au-delà de 60 % de confiance. Un ennemi en garde, loin du joueur, ne bouge pas.
- **Page** : émulateur JS à tableaux typés (`jeu2/vm_rapide.js`, étages 1 et 2 sur 65 536 mots), boucle à 60 pas par seconde pour les commandes, tour des ennemis toutes les 300 à 620 ms avec interpolation, visée à la souris, pavé tactile, mini-carte, état du joueur et des ennemis en mots hex. Images identiques entre Python et JS (5 sur 5) ; parties simulées : ennemis en garde tant que le joueur est loin, réveil et capture en 1,4 s à 3 cases, 4,0 s à 6 cases.
- **Limites** : pas de son ; le ressenti n'est pas testé par un humain ; textures en 4 couleurs ; pas de sol texturé ni d'éclairage dynamique ; vitesse sur téléphone non mesurée ; niveau unique.

### Idée : extension de la carte par fréquences (à prototyper)

- Chaque morceau de carte (16 × 16 cases, une tranche du cube) reçoit une fréquence signature ; « additionner les cubes » revient à les adresser côte à côte par leur fréquence, comme des bancs de mémoire sur des canaux de longueur d'onde. L'étage (quit A3) donne déjà quatre tranches ; les fréquences en ajouteraient autant que de canaux (environ 88 en bande C).
- Ce n'est pas une addition physique des valeurs (deux canaux qui se recouvrent se brouillent) : c'est un adressage. Test proposé : une carte de 2 × 2 morceaux reliés par des passages, chaque morceau chargé à la demande quand le joueur s'en approche, en comptant les instructions de chargement.

### Jeu 3 : monde étendu par signatures et points de vie (`jeu3/`)

- **Monde de 32 × 32** (`generer_monde.py`, `donnees_monde.vtx`, `monde3.vtx`) : quatre morceaux de 16 × 16 (des tranches du cube), chacun avec une signature de fréquence (do, mi, sol, la) rangée dans un mot à quatre voies. Le répertoire est rangé dans le désordre ; la partition dit quelle signature va à quelle place ; le chargeur retrouve chaque morceau par GDOT, comme la mémoire associative (69 174 instructions pour tout le monde). Morceaux à la bonne place : 100 % jusqu'à 30 niveaux de bruit sur la signature, 98 % à 60, 78 % à 90, 75 % à 120.
- **Points de vie** : 100 au départ ; un ennemi en attaque au contact retire 15 points, puis deux tours d'invulnérabilité ; trois trousses rendent 35 points. 702 tours avec ennemis : points de vie et invulnérabilité conformes au calcul Python 702 fois sur 702 ; aucun ennemi dans un mur ni superposé. 120 parties du joueur seul identiques au modèle Python.
- **Huit ennemis** (`ennemis32.vtx`) : parcours en largeur sur 1 024 cases, double brin, 161 000 instructions par tour.
- **Erreur trouvée par le test** : deux ennemis étaient posés dans des piliers ; le générateur vérifie maintenant que chaque objet est sur une case libre.
- **Équilibre** : un pilote automatique qui ignore les ennemis atteint la sortie avec des ennemis lents (48 s, 10 points de vie restants) et perd avec des ennemis moyens ; les ennemis lents sont le réglage par défaut.

### Traducteur du code machine vers JavaScript (`jeu3/vm_traduite.js`)

- Chaque bloc de base du code machine devient une fonction JavaScript compilée une fois (542 blocs, 4 393 instructions pour le jeu), les opérandes, les étages et les constantes `LDI` sont résolus à la traduction. Le nombre d'instructions est compté par bloc.
- **Vérifié** : mêmes images, même mémoire et même nombre d'instructions que Python et que l'émulateur instruction par instruction (6 états sur 6).
- **Vitesse** (Node) : 1,8 ms par image contre 6,1 ms, soit 3,4 fois plus vite ; environ 711 millions d'instructions SPU par seconde ; préparation 23 ms.
- **Hypothèse** : le code ne se modifie pas lui-même (vrai pour tout ce que produit le compilateur vtx).

### Feuille de route vers un vtx autonome et plus rapide

1. **Back-end natif** : traduire le code machine en WebAssembly, puis en code machine x86 ou ARM ; le port Rust peut en être la base. Objectif mesurable : le même programme vtx aussi rapide que la même logique écrite en C.
2. **Compilateur optimisant** : allocation de registres (aujourd'hui trois registres de travail et beaucoup de PUSH et POP), propagation des constantes, déroulage des petites boucles, mise en ligne des petites fonctions comme `voie`. Le jeu passe la majorité de son temps dans ces motifs.
3. **Auto-hébergement** : réécrire le compilateur vtx en vtx (analyseur, générateur, assembleur), puis le compiler avec lui-même ; c'est le critère classique d'un langage autonome. Prérequis : chaînes et tableaux d'octets, entrées et sorties de fichiers.
4. **Avantage propre** : vtx ne peut pas battre JavaScript ou Python sur leur propre machine ; il peut les battre là où le cube apporte quelque chose : `gdot` et `gemv` exécutés par un moteur matriciel (le jeu en fait déjà le cœur de l'animation, de la décision et du chargement), et la mémoire associative native.

### vtx 0.4 : flottants et 64 bits (vérifié)

- **Instructions du SPU** : FADD, FSUB, FMUL, FDIV, FEQ, FLT, FLE, FSQRT, ITOF, ITOFS, FTOI, FROUND (IEEE 754 binary32, arrondi au plus proche pair, NaN unique 0x7FC00000) ; ADC, SBC, MULHU pour les longs. Spécification passée en v0.5.
- **Langage** : littéraux `1.5`, `2e3`, `5L` ; annotations `soit x: flottant = 0;`, `fonction f(a: long): flottant` ; conversions implicites entier vers flottant et entier vers long, toutes les autres explicites (`flottant`, `flottant_signe`, `entier`, `arrondi`, `long`, `long_signe`, `long_de`, `bas`, `haut`, `bits`, `comme_flottant`, `racine`) ; `abs`, `min`, `max` pour les trois types ; division, reste et décalages des longs dans le prélude, compilés seulement s'ils servent ; `exp2` en flottant (erreur relative au plus 7,4 × 10⁻⁷, 130 instructions).
- **Vérifié** : code machine identique avant et après pour 342 programmes existants (réels, aléatoires, tests) ; 28 800 résultats flottants contre numpy float32, valeurs spéciales comprises (NaN, infinis, zéros signés, sous-normaux) : 0 écart ; 15 984 mots de 64 bits contre les entiers exacts de Python, bords compris : 0 écart ; 9 programmes typés sur 9 ; 7 erreurs de typage sur 7 avec message et ligne ; Java, JavaScript interprété et JavaScript traduit identiques à Python sur 19 programmes typés ; toute la non-régression tenue (52 tests, différentiel 1 000 programmes, priorités, budgets, bibliothèque, virgule fixe, puzzle, ennemis, commandes, niveau, animation).
- **Coût** : une opération sur deux longs coûte en moyenne environ 500 instructions (division bit à bit comprise) ; addition et soustraction 2 instructions plus le chargement.
- **Corpus de conformité** porté à 465 programmes (programmes typés, `exp2` et chargement du monde compris) : Python, Java, JavaScript interprété et JavaScript traduit identiques sur les 465 (sorties, nombre d'instructions, mémoire des étages 1 à 3).

### Jeu 3, version 3 (`jeu3/`)

- **Ennemis en huit directions** : parcours en largeur à huit voisins, diagonale permise seulement si les deux cases qui la bordent sont libres. Test du monde avec le réglage final : 830 tours, points de vie et invulnérabilité conformes au calcul Python 830 fois sur 830, 274 pas en diagonale, aucune violation (mur, superposition, coin coupé, saut de plus d'une case). Coût : environ 223 000 instructions par tour des ennemis.
- **Dégâts** : 10 points par ennemi en attaque sur l'une des huit cases voisines, trois tours d'invulnérabilité. Un pilote automatique qui ignore les ennemis atteint la sortie avec des ennemis lents (48 s, 50 points de vie au plus bas).
- **Confiance flottante** : la confiance du comportement proposé (l'hypothèse ARN) est calculée en flottant avec `exp2` ; seuil 0,6 ; affichée pour chaque ennemi.
- **Correction** : la mini-carte ne réservait que 16 × 16 pixels pour un monde de 32 × 32 cases, d'où l'affichage faux en haut à droite ; elle fait maintenant 32 × 32.

### Débogueur au niveau du source (`vtx.py deboguer`, `debogueur/`)

- **Fonctionnement** : le compilateur émet des directives (`.ligne`, `.fonction`, `.var`) que l'assembleur met de côté : le code machine ne change pas (342 programmes sur 342 identiques à l'octet). L'importation garde une carte des lignes : chaque arrêt et chaque erreur de compilation indique le bon fichier et la bonne ligne.
- **Commandes** : pas, suivant (par-dessus les appels, repéré par le pointeur de cadre R13), sortir, continuer, points d'arrêt par ligne et par fichier, valeurs typées (entier avec lecture signée, flottant, long de 64 bits), pile d'appels, mémoire, registres.
- **Vérifié** (`debogueur/test_debogueur.py`) : 16 vérifications sur 16 (séquence de pas à travers deux fichiers, pile, sortie de fonction, pas par-dessus, point d'arrêt dans une boucle d'un fichier importé avec les valeurs de i et du total à chaque tour, long de 64 bits, entier négatif, même nombre d'instructions qu'une exécution normale, session en ligne de commande). Sur le jeu complet (572 instructions source, 43 fonctions) : arrêt dans `blesser()` au moment où un ennemi touche le joueur, pile `blesser`, `tour_complet`, `principal`.
- **Limites** : « sortir » s'arrête à l'instruction suivante de l'appelant (le reste de la ligne d'appel est exécuté) ; pas de points d'arrêt conditionnels ni de surveillance d'une case mémoire.

### Idée : texture volumique dans le cube (à prototyper)

- Au lieu de déplier l'objet en UV, chaque point de l'objet prend la couleur du point correspondant d'un volume en 3D (texture volumique ou solide). Un étage adresse 2^24 mots, soit exactement 256 × 256 × 256 : un étage peut contenir un volume complet de 256³ couleurs `#RRGGBBAA`. Les quatre étages peuvent porter quatre attributs (couleur, normale, rugosité et métal, émission) pour un rendu PBR.
- Coût : 64 Mo par étage plein ; la finesse dépend du nombre de points (la mémoire), le 64 bits servant à adresser au-delà de 256³ et à garder des coordonnées précises.
- Sphère et cube : une texture d'environnement sphérique se range en cube (cubemap : la plus grande composante de la direction choisit la face) ; un point du cube normalisé donne un point de la sphère.

### Partition automatique des tâches (`vtx.py partition`, `partition/`)

- **Principe** : toute suite d'au moins deux appels de fonctions écrits comme instructions devient un accord. Le compilateur calcule les lectures et écritures de chaque appel (zones des tableaux, cases constantes, étage entier pour une adresse calculée, tous les étages pour un étage variable, entrées et sorties), fonctions appelées comprises (point fixe), puis range les tâches sans conflit dans une même mesure et donne à chaque fonction une note (la4 = 440 Hz pour la première, canal optique 193,70 THz). Rien n'est à écrire dans le programme.
- **Vérifié** (`partition/test_partition.py`) : démonstration à six tâches rangée en trois mesures comme attendu, mêmes sorties, même mémoire et même nombre d'instructions dans l'ordre écrit, l'ordre de la partition et cinq ordres mélangés dans chaque mesure ; 15 paires de tâches dirigées sur 15 bien placées (chaque sorte de conflit sépare, chaque absence de conflit réunit) ; 300 programmes aléatoires (150 à conflits nombreux, 150 à tâches souvent indépendantes avec 268 mesures à plusieurs tâches) identiques dans tous les ordres permis ; code machine des 343 programmes existants inchangé.
- **Temps** : sur la démonstration, 2 250 521 instructions de tâches en séquence contre 1 728 570 si chaque mesure joue ses tâches ensemble, soit un gain de 1,30 (le flou, à lui seul 1,45 million d'instructions, domine). Dans le jeu, les quatre accords trouvés sont tous en conflit (même tableau ou même zone) : aucun gain, ce qui est juste.
- **Limites** : analyse au niveau du tableau entier et de l'étage entier pour une adresse calculée, donc prudente ; seules les suites d'appels forment des tâches ; le temps joué ensemble est mesuré dans l'émulateur, sans coût de synchronisation entre mesures.

### Boucles en segments (vtx 0.4)

- **Syntaxe** : `pour i dans 0..TAILLE en segments { … }` découpe la boucle en 4 segments (un quit) ; `en 16 segments` de 2 à 64. Chaque segment devient une tâche de la partition.
- **Preuve d'indépendance** : écritures de tableau à la case de l'indice (`t[i + c]`, un seul décalage par tableau), aucune lecture du tableau écrit, aucune autre écriture lue par les autres ; sinon, segments joués l'un après l'autre. Un segment ne peut modifier aucune variable extérieure, ni sortir de la boucle (erreurs de compilation).
- **Démonstration** (`partition/orchestre_segments.vtx`) : la préparation de l'image et le flou écrits en segments ; mêmes sorties et même mémoire que la version sans segments ; 3,8 % d'instructions en plus (découpage) ; temps joué ensemble 658 141 instructions au lieu de 1 728 570 : gain de 3,55 au lieu de 1,30. L'histogramme (516 372 instructions) limite maintenant : il écrit à une case calculée (`histo[g]`) et ne se découpe pas en segments sans tableau par segment.
- **Mesure du temps** : un accord imbriqué (les segments du flou) raccourcit la tâche qui le contient (le flou dans l'accord principal).

### Tableaux cumulés et noms gaulois des segments (vtx 0.4)

- **Idée** (de l'utilisateur, par l'image des segments de piston) : nommer chaque segment, et découper aussi l'histogramme. Un histogramme écrit à une case calculée (`histo[g]`), donc ses segments se gênent ; la réponse est une copie du tableau par segment, additionnées à la fin.
- **Syntaxe** : `pour i dans 0..TAILLE en segments cumulant histo { … histo[g] = histo[g] + 1; }` ; plusieurs tableaux : `cumulant h, ps` ; champs de structure permis.
- **Sûreté** : le tableau cumulé ne s'écrit que sous la forme `T[x] = T[x] + v`, `v + T[x]` ou `T[x] - v` (même case, `v` sans lecture de `T`) ; toute autre lecture, adresse calculée ou fonction appelée qui l'atteint est une erreur de compilation. L'addition sur 32 bits ne dépend pas de l'ordre : le résultat est exactement celui de la boucle ordinaire. Ne marcherait pas avec des flottants (l'addition flottante dépend de l'ordre) : non permis pour l'instant, faute de type dans le tableau.
- **Mise en œuvre** : copies dans `@3[0xE00000..0xF00000]` (zone réservée, un tableau déclaré là est refusé) ; chaque segment remet sa copie à zéro puis travaille dessus ; après l'accord, une boucle ajoute les copies dans le tableau. La zone des copies compte comme lue et écrite par la tâche, pour la partition englobante.
- **Noms** : ordinaux gaulois du compte de La Graufesenque : *cintux, allos, tritios, petuarios, pinpetos, suexos, sextametos, oxtumetos, nametos, decametos* ; tâches nommées `histogramme·cintux`, etc. Seuls les noms des directives `.tache` changent : code machine identique pour tous les programmes existants.
- **Mesure** (`partition/orchestre_cumul.vtx`, l'histogramme en `segments cumulant histo`) : 2 422 666 instructions de tâches (+3,7 % : remise à zéro, adresses des copies, somme finale), 519 572 jouées ensemble ; gain **4,33** par rapport au programme d'origine joué en séquence (2 250 521 instructions) ; 3,42 avec les seuls segments, 1,30 sans segments (les 3,55 notés plus haut se rapportaient à la version en segments jouée en séquence). Chaque segment d'histogramme dure 153 893 instructions ; la limite est maintenant le flou (377 791 par segment).
- **Selon le nombre de segments et de canaux** (même programme, `en N segments` partout) : 4 segments → 4,33 ; 8 segments → 7,53 avec 8 canaux (4,33 avec 4 canaux) ; 16 segments → 11,93 sans limite de canaux, 7,53 avec 8 (gains rapportés au programme d'origine en séquence). Le gain suit le nombre de canaux du SPU : le découpage ne crée pas de travail parallèle au-delà de ce que la machine peut jouer. Coût du découpage : +4,7 % d'instructions à 16 segments.

### Émulateur en Rust (`vtx-rs/`)

- **Contenu** : `src/main.rs`, sans aucune bibliothèque externe (se compile sans accès à crates.io). Même sémantique que Python, Java et JavaScript, flottants et instructions 64 bits compris. Commandes `corpus` (rejoue le corpus de conformité) et `session` (appels successifs partageant la mémoire, chronométrés).
- **Vérifié** : 465 programmes du corpus de conformité, sorties, nombre d'instructions et mémoire identiques à Python (0 écart), y compris dans un dossier neuf par `verifier.py`.
- **Vitesse** (même ordinateur, une image du jeu de 1 372 871 instructions) : Rust interprète 3,6 ms (378 millions d'instructions par seconde) ; JavaScript interprète 6,4 ms (213 millions) ; JavaScript traduit 2,0 ms (675 millions). L'interprète Rust est 1,8 fois plus rapide que l'interprète JavaScript, mais plus lent que la traduction JavaScript, qui compile chaque bloc une fois.
- **Suite** : traducteur vers le code machine de l'ordinateur avec Cranelift (bibliothèque Rust, à compiler chez l'utilisateur : le registre crates.io est inaccessible depuis l'environnement de Claude), puis cible WebAssembly pour la page du jeu.

### Moteur V6 : 6 cylindres, 18 segments au plus (vtx 0.4)

- **Décision** (de l'utilisateur, par l'image du V6 essence à 3 segments par piston) : le SPU a 6 canaux, appelés cylindres ; une boucle se découpe en 6, 12 ou 18 segments (6 × 1, 2 ou 3 temps). `en segments` vaut 6 ; `en N segments` (2 ≤ N ≤ 18) est arrondi au multiple de 6 supérieur.
- **Pourquoi des multiples de 6** (mesuré sur `orchestre_cumul.vtx`, gains rapportés au programme d'origine en séquence) : sur 6 cylindres, 6 segments → 6,04 ; 16 segments → 5,50 (3 tours dont le dernier laisse 2 cylindres à vide) ; 18 segments → 6,04. Sur 8 canaux, 18 segments ne donnent aussi que 6,04 (8 + 8 + 2). Le gain plafonne au nombre de cylindres ; plus de segments ne sert qu'à équilibrer des segments inégaux.
- **Noms** : jusqu'à 6, le cylindre (`flou·tritios`) ; au-delà, cylindre·temps (`flou·tritios·allos`).
- **Jeu, une image** (`jeu3/image_mesure.vtx`) : 1 372 807 instructions par image, dont `rendre3` 1 251 872 (91 %) et `dessiner_sprites` 120 935. Gain actuel : **aucun**. Les sprites lisent l'image que le rendu écrit, donc les deux restent en séquence ; et la boucle des colonnes ne peut pas encore se découper, car `colonne` est une fonction appelée qui écrit `cadre` à une adresse calculée (`q = x + y·W`) et partage le tableau `pals`. Plafond si les 256 colonnes étaient prouvées indépendantes sur 6 cylindres : 1 251 872 / 6 + 120 935 ≈ 329 600 instructions, soit environ ×4,2 par image (calcul, pas mesure).
- **Rappel** : ces gains sont comptés en instructions sur un SPU à 6 cylindres. Les émulateurs actuels (Python, Java, JavaScript, Rust) jouent toujours une instruction après l'autre ; pour voir le gain sur un PC, il faut un émulateur qui joue chaque cylindre sur un cœur du processeur (fils d'exécution en Rust).

### Correction : les cylindres sont partagés entre les niveaux (simulation refaite)

- **Erreur trouvée** (en mesurant sur 2 cœurs : gain 2,34, impossible) : l'ancien calcul donnait à chaque accord imbriqué ses propres canaux. Les 6 segments de l'histogramme et les 6 du flou, joués dans la même mesure, comptaient donc sur 12 canaux alors qu'on en annonçait 6. Les gains « sans limite » étaient justes ; les gains « sur N canaux » étaient trop beaux.
- **Nouveau calcul** (`simuler_accord`) : un seul jeu de N cylindres pour tous les niveaux ; une tâche prête prend un cylindre libre, la plus longue d'abord ; une tâche qui ouvre un accord imbriqué rend son cylindre et attend. Vérifié : sur 1 cylindre, durée = séquence ; jamais moins que séquence / N ; plus de cylindres n'est jamais plus lent.
- **Chiffres corrigés** (`orchestre_cumul.vtx`, gains rapportés au programme d'origine en séquence, 2 250 521 instructions) :

| segments | 1 cœur | 2 | 4 | 6 | 8 | sans limite |
|---|---|---|---|---|---|---|
| 6 | 0,92 | 1,78 | 3,11 | 4,72 | 5,23 | 6,04 |
| 12 | 0,92 | 1,77 | 3,33 | 4,71 | 5,58 | 9,97 |
| 18 | 0,91 | 1,77 | 3,24 | 4,70 | 5,70 | 12,75 |

- Les « ×6,04 sur 6 cylindres » et « ×4,33 sur 4 canaux » notés plus haut étaient faux : c'est ×4,72 sur 6 cœurs et ×3,11 à 3,33 sur 4. La règle « multiple de 6 pour qu'aucun cylindre ne tourne à vide » ne tient plus aussi bien : comme l'histogramme et le flou se partagent les cylindres, les tours incomplets se comblent. Sur 4 cœurs, 12 segments font le mieux ; sur 8, 18.
- **Adaptation à la machine** : le nombre de segments est fixé à la compilation, le nombre de cylindres est celui des cœurs de la machine hôte (`cylindres_machine()`), ou `--cylindres N`. Sur 1 cœur, le découpage coûte 8 % (0,92) : rien à gagner, un peu à perdre.
- **Décision** (validée par l'utilisateur) : `en segments` vaut désormais 12 (au plus 18, arrondi au multiple de 6).
- **Réserve de cœurs** (idée de l'utilisateur) : par défaut, un cœur est laissé au système ; `--laisser N`. Sur 4 cœurs, 3 cylindres donnent 2,81 au lieu de 3,63 : c'est le prix de la fluidité du reste de la machine.

### Ombre binaire du cube (`ombre/`)

- **Idée** (de l'utilisateur) : un cube « rustique » à valeur binaire, ombre du cube chromatique. Mise en œuvre : 1 bit par voxel, 1 si la voie alpha (densité) atteint le seuil 128 ; 32 voxels par mot, donc 1/32 du volume. Une ombre grossière ajoute 1 bit par bloc de 8×8×8.
- **Démonstration** (`ombre/ombre.vtx`) : volume N³ dans l'étage 1 (une montagne enneigée sur un sol de neige, une sphère rouge), ombres calculées en segments, une image N×N avec un rayon par pixel. Trois modes : lire le volume à chaque pas, lire l'ombre fine, sauter d'un coup les blocs vides de l'ombre grossière. Le saut est exact : on calcule le nombre de pas jusqu'à la sortie du bloc sur chaque axe.
- **Vérifié** (`ombre/test_ombre.py`, référence numpy indépendante) : 32³ sur l'émulateur Python, ombre, ombre grossière et image identiques pixel par pixel dans les trois modes ; 60 scènes aléatoires (alphas 0, 1, 127, 128, 129, 255) identiques ; 64³, 128³ et 256³ sur la machine Rust, sommes de contrôle identiques à la référence.
- **Mesures du rendu** (instructions par image) :

| volume | lire le volume | ombre fine | ombre grossière | gain |
|---|---|---|---|---|
| 64³ (image 64×64) | 18 898 449 | 19 728 018 | 14 933 579 | 1,27 |
| 128³ (128×128) | 149 968 181 | 156 736 450 | 105 513 317 | 1,42 |
| 256³ (256×256) | 1 191 568 052 | 1 245 991 986 | 799 797 479 | 1,49 |

- **Ce que ça apprend.** (1) L'ombre fine ne fait pas gagner d'instructions : lire un bit coûte plus cher que lire le mot. Son intérêt est la place (32 fois moins), donc le cache et la bande passante d'une vraie machine, que l'émulateur ne compte pas. (2) Le saut des blocs vides gagne, et de plus en plus avec la taille. (3) Surtout, une image 256×256 tracée dans un volume 256³ coûte environ 800 millions d'instructions, soit 3,8 s sur la machine Rust (406 millions par seconde). C'est 36 fois le budget d'une image à 30 images par seconde. Pour l'arène au dragon, un volume complet tracé pas à pas est donc exclu tel quel. Pistes : une montagne en carte de hauteurs (un parcours en 2D par colonne, beaucoup moins cher), un dragon en voxels dans un petit volume seulement, des niveaux d'ombre plus grossiers (blocs de 32), et un parcours voxel par voxel exact au lieu de pas fixes.
- **Machine Rust** : nouvelle commande `vtx-spu lancer FICHIER [MAX_PAS]` (programme « mots;entrées », affiche les instructions, la durée et les sorties).

### Compression du cube par blocs et palettes, à la manière ADN / ARN (`compression/`)

- **Principe** : le volume est découpé en blocs de 8×8×8 = 512 voxels ; chaque bloc prend la forme la plus courte. Vide : 0 mot. Uniforme : 1 mot. Au plus 4 couleurs : palette de 4 mots et **1 quit par voxel** (36 mots). Au plus 16 couleurs : palette et 4 bits par voxel (80 mots). Sinon brut (512 mots). Un répertoire donne un mot par bloc : forme et position.
- **ADN / ARN** (piste de l'utilisateur : T en transition vers U) : la forme comprimée est l'ADN, rangée et passive ; transcrire un bloc (T devient U), c'est le recopier en clair dans une zone de travail, l'ARN, la seule qu'on traite. On peut aussi lire un voxel directement dans l'ADN, sans transcrire le bloc (`lire_adn`), ce qu'un format comme zip ne permet pas.
- **Vérifié** (`compression/test_compression.py`, référence Python indépendante) : 32³ sur l'émulateur Python, 8 scènes aléatoires couvrant les cinq formes, puis 64³, 128³ et 256³ sur la machine Rust ; répertoire et données identiques à la référence, et chaque bloc transcrit redonne exactement le volume.
- **Taux** sur le volume de démonstration : 32³ → 10,3 ; 64³ → 22,9 ; 128³ → 26,5 ; **256³ → 35,5** (473 220 mots au lieu de 16 777 216 : le volume tient dans 3 % d'un étage). Aucun bloc brut : la montagne n'a que quelques couleurs par bloc.
- **Limites** : la scène est synthétique, avec peu de couleurs ; une vraie texture (photo, bruit fin) aurait beaucoup de blocs bruts et un taux bien plus faible. Pas encore mesuré : le coût d'une lecture directe dans l'ADN comparé à une lecture en clair.

### Logique à quatre valeurs (`logique/`)

- **Origine** : idée de l'utilisateur (vrai, faux, variable, et l'antimatière ; un essai précédent en Rust avait tourné à l'enfer). Forme retenue : la logique de Belnap (1977), avec deux bits de preuve par valeur, v et f, rangés dans un quit. Inconnu = aucune preuve, en dehors du spectre vrai / faux ; variable = preuves dans les deux sens, le bruit. L'antimatière devient l'opération `anti`, qui échange inconnu et variable ; superposés, le cube et l'anti-cube échangent les triangles rouge-vert-bleu et cyan-magenta-jaune (`figures/cube-anticube-logique.png`).
- **Pourquoi c'est simple ici et pas en Rust** : avec deux bits de preuve, toutes les opérations sont des ET / OU / échanges de bits, sans table de 16 cas. Et la même instruction traite 16 logiques rangés dans un mot.
- **Langage** : type `logique`, valeurs `inconnu`, `faux`, `vrai`, `variable`, opérations `et4`, `ou4`, `non4`, `anti`, `fusion`, `consensus`, conversions, instruction `selon`. `vrai` et `faux` gardent leur sens d'entiers 1 et 0 (aucun programme existant ne change : code machine identique pour les 78 programmes et tests), et deviennent des logiques là où un logique est attendu. Un logique ne sert jamais de condition directe.
- **Vérifié** (`logique/test_logique.py`) : tables complètes contre la définition, 28 800 opérations sur des mots de 16 logiques, `selon`, double sens de vrai / faux, 11 erreurs refusées.
- **Démonstration** (`logique/capteurs.vtx`) : 4 096 portes vues par deux capteurs bruités. Résultat : vrai 1 636, faux 1 647, inconnu 62, variable 751, identique à la référence par trois méthodes. Instructions : booléens à l'ancienne 162 803 ; un logique par porte 146 447 ; **16 portes par mot 58 398, soit ×2,79**. La fusion elle-même ne coûte qu'un `OR` pour 16 portes ; l'essentiel du reste est le comptage des bits. Une instruction de comptage de bits dans le SPU augmenterait nettement le gain (à mesurer).

### Instructions QEGAL et COMPTE, tableaux de quits, génomique (`genomique/`)

- **SPU** : deux instructions nouvelles. `QEGAL` (0x4F) compare les 16 quits de deux mots et met 1 dans le bit bas de chaque quit égal ; `COMPTE` (0x50) compte les bits à 1. `nb_bits(qegal(a, b))` donne le nombre de quits égaux en 2 instructions. Ajoutées aux machines Python, Rust et JavaScript (interprète et traduction) ; corpus de conformité porté à 468 programmes (310 paires de mots, dont les bords, contrôlées contre une référence indépendante, plus les capteurs en deux modes) : 0 écart sur les quatre machines.
- **Machine Java retirée** (décision de l'utilisateur, qui se concentre sur Rust) : Rust la remplace ; les machines JavaScript restent pour le jeu dans le navigateur.
- **Langage** : `qegal()`, `nb_bits()` (et non `compte()`, nom trop courant que des programmes utilisent déjà pour leurs fonctions) ; tableaux `de quits` et `de logique`, rangés 16 par mot. Lecture et écriture d'un élément traduites par le compilateur ; un second tableau ordinaire au même endroit donne la vue mot par mot (les deux regards sur la même case : l'élément et les 16 quits d'un coup).
- **Démonstration** (`genomique/motif.vtx`) : chercher un motif de 16 bases dans un génome de 16 384 bases avec au plus 2 différences. 13 positions trouvées, identiques à la référence dans les quatre modes. Instructions : une base par mot 6 171 790 ; tableau de quits lu base par base 14 290 814 (×0,43 : ranger coûte cher si on lit élément par élément) ; 16 bases d'un coup en calcul de bits 1 848 818 (×3,34) ; **avec QEGAL et COMPTE 1 013 999 (×6,09)**, et 16 fois moins de mémoire.
- **Leçon** : le quaternaire paie quand on traite les 16 quits ensemble, pas quand on les range seulement. Prochaine étape : que le compilateur réécrive seul une boucle élément par élément en boucle de 16 d'un coup (réécriture prouvée, comme les segments).

### Réécriture automatique en 16 éléments d'un coup (`vectorise/`)

- **Idée** (de l'utilisateur : « une case où tout s'affiche en même temps, 16 quits à la fois », et une « compilation en amont ») : le programmeur écrit élément par élément, le compilateur réécrit la boucle pour traiter un mot, donc 16 éléments, par tour.
- **Mise en œuvre** : les accès aux tableaux rangés restent sous forme haute pendant la lecture d'une fonction ; une passe (`vectoriser`) reconnaît les boucles `pour i dans a..b { T[i] = … }` dont chaque valeur ne lit que des éléments d'indice `i` par des opérations quit par quit, puis une passe (`abaisser`) traduit tout en mots. Les bornes sont calculées une fois ; le début et la fin qui ne remplissent pas un mot sont traités élément par élément (boucles vides comprises). Toute autre boucle reste inchangée.
- **Vérifié** (`vectorise/test_vectorise.py`) : 400 programmes aléatoires (logiques et quits, bornes constantes ou lues à l'exécution, opérations interdites et indices décalés mêlés pour vérifier qu'ils ne sont pas réécrits) : sorties et mémoire identiques avec et sans réécriture 400/400 ; 244 programmes réécrits. Code machine inchangé pour les 81 programmes et tests existants.
- **Mesures** : fusion de 4 096 témoignages : tableau ordinaire 118 790 instructions, tableau rangé lu élément par élément 434 182, **réécrit 7 735 (×15,4 sur le tableau ordinaire)**. Comparaison de 16 384 bases : 454 656, 1 671 174, **30 775 (×14,8)**. Le plafond théorique est ×16.
- **Boucles qui comptent et qui somment** (ajout) : `si E1 == E2 { n = n + 1; }` (ou `!=`) devient `n = n + nb_bits(qegal(…))` par mot, `n = n + E` devient la somme des 16 quits (bits bas + 2 × bits hauts). Condition trouvée par le test aléatoire : la valeur d'un élément doit tenir dans son quit (`cmp3` et `qegal` remplissent les 15 autres quits du mot, ce qui fausse une somme ou une comparaison faite élément par élément). 400 programmes aléatoires identiques avec et sans réécriture. Compter les bases égales sur 16 384 : 327 710 instructions → 30 775 (×10,6).
- **Pas encore** : les indices décalés (`T[i + 1]`) ne sont pas réécrits ; la génomique (fenêtre glissante) demande encore le mot à mot écrit à la main.

### Feu de camp : ombre quaternaire et PBR (`feu/`)

- **Demande** : simuler un feu de camp réaliste, le modéliser en vtx et en faire le rendu PBR en vtx ; chaque voxel analysé, ombre quaternaire 0 vide, 1 brume (flammes, fumée), 2 plein (PBR complet et arrêt du rayon), 3 inconnu (pas encore analysé) ; le rayon traverse l'objet sans confondre les faces. (La recherche d'image de référence n'a rien rendu : scène construite d'après la forme habituelle d'un feu de camp.)
- **Scène** (`scene.vtx`, 128³ dans l'étage 1) : voxel `#MMVVCCAA` (matière, variation, chaleur, densité). Sol de neige et cendre, 11 pierres (ellipsoïdes à bord irrégulier), 5 bûches en tipi (cylindres en arithmétique entière ; bas carbonisé avec braises), lit de braises, marmite en fonte creuse, flammes (brume émissive, chaleur décroissante avec la hauteur, langues par bruit), fumée (brume qui dérive et s'élargit). Identique à une référence Python indépendante (197 245 voxels non vides).
- **Ombre quaternaire** (`rendu.vtx`) : un quit par voxel dans un tableau `de quits`, tout à 3 (inconnu) au départ. Un voxel n'est analysé que quand un rayon l'atteint : état selon la densité (deux seuils), et pour un plein ses 6 faces (lesquelles touchent du non plein) et sa normale (gradient sur les 26 voisins), rangées dans @3[v]. Image complète : **86 278 voxels analysés sur 2 097 152 (4 %)**, 1 097 millions d'instructions au lieu de 1 393 millions si tout est analysé d'avance, image identique.
- **Rayon** : parcours exact voxel par voxel (Amanatides et Woo), en flottants ; il connaît toujours sa face d'entrée. Brume : la flamme émet selon sa chaleur, la fumée absorbe et diffuse la lumière du feu ; le rayon continue. Plein : PBR (Cook-Torrance : distribution GGX, géométrie de Smith-Schlick, Fresnel de Schlick ; albédo, rugosité, métal ; braises émissives), deux lumières (le feu, avec ombres portées par un second parcours, et la lune), ambiance de nuit, puis arrêt. Une normale qui tournerait le dos au rayon est remplacée par celle de la face d'entrée : vérifié, 0 cas sur l'image entière.
- **Vérifié** (`feu/test_feu.py`) : scène identique à la référence ; voxel touché et face d'entrée identiques à une référence en flottants 32 bits pour tous les pixels qui touchent un voxel plein (53/53 en rapide, sur 400 pixels en complet) ; analyse à la demande = analyse complète.
- **Coût** : environ 1,1 milliard d'instructions par image 256 × 256, soit 2,9 s sur la machine Rust : une image fixe, pas encore du temps réel. Rendu encore en blocs (voxels de 128³, un rayon par pixel).
- **Suites possibles** : plusieurs rayons par pixel (bords lissés), flammes animées, volume 256³, saut des blocs vides par l'ombre quaternaire (16 voxels testés d'un coup avec `qegal`), et jouer les rayons sur les cœurs avec le multicœur Rust.

### Feu animé par la mémoire du cube, comme Pégase (`feu/anime.vtx`)

- **Demande** : modélisation et animation par le cube ; flammes animées, luminosité variable. (Précision donnée à l'utilisateur : aucun logiciel de modélisation 3D n'est utilisé ; la scène est écrite en équations dans vtx, le PBR aussi. **Coatvtx** est le nom retenu pour le futur programme vtx de modélisation, de matériaux et d'animation.)
- **Principe repris de Pégase** : 6 souvenirs de feu (calme, vif, rafale à gauche, rafale à droite, braises, flambée). Clé = mot du cube #RRGGBBAA (chaleur, vent, hauteur, agitation) ; deux mots de valeurs, quatre paramètres par mot (hauteur des flammes, rayon, penchant, vitesse de montée des langues ; puissance de la lumière, teinte, seuil des langues, balancement). À chaque image, une requête qui évolue avec le temps (chaleur et hauteur qui respirent, vent qui tourne lentement, agitation qui crépite) est comparée aux clés par la distance du cube ; poids 65536 / 2^(écart >> 11), un softmax en base 2 ; paramètres = moyenne pondérée voie par voie.
- **Image par image** : les flammes et la fumée sont effacées puis refaites avec ces paramètres ; les langues et la fumée montent (le bruit est lu plus bas à chaque image) ; la flamme se courbe dans le vent (penchant proportionnel au carré de la hauteur) ; la lumière du feu change de puissance et de teinte ; l'ombre quaternaire repart de « inconnu ».
- **Corrections en cours de route** : un souvenir avait un penchant de 2 au lieu de 128 (erreur de saisie hexadécimale), ce qui couchait la flamme d'un coup ; le rappel trop vif (écart >> 10) sautait d'un souvenir à l'autre, adouci à >> 11 ; le penchant linéaire donnait une lame droite, remplacé par une courbe ; la fumée pouvait sortir du volume par grand vent, son penchant est réduit.
- **Vérifié** : pour chaque image, les 8 paramètres et le volume complet sont identiques à une référence Python indépendante (6 images sur 6 à la mise au point, 3 ou 8 dans le test).
- **Résultat** : `feu/feu-anime.gif`, 24 images 256 × 256, 26,5 milliards d'instructions, 70 s sur la machine Rust (environ 3 s par image).
- **Suite décidée** : l'autonomie avec Rust (avant Coatvtx), sans hésiter à utiliser la logique à quatre valeurs.

### vtx 0.5, étape 1 : texte, tas, références, canaux (vers l'autonomie)

- **Décision** (de l'utilisateur) : autonomie totale, vtx se compile lui-même et reste un langage spécifique. Plan dans `vtx-0-5-autonomie.md`. Ordre ajusté (proposé, pour ne pas écrire le compilateur deux fois) : la machine Rust ne fait que la machine ; le compilateur écrit en vtx, embarqué dans `vtx.exe`, remplacera `vtx.py`.
- **Langage** : caractères `'é'`, textes `"…"` (longueur puis un caractère par mot, rangés après le code), `nul`, références à des structures (variables, paramètres, retours et champs typés ; `a.b.c = x`), tas dans l'étage 3 (`nouveau`, `nouveau_de`, `tas_marque`, `tas_retour`), fonctions de texte au prélude. Une référence est une adresse globale : l'étage dans les bits 24 et 25, ce qui permet de lire un texte rangé avec le code (étage 0) comme un bloc du tas (étage 3).
- **SPU** : trois instructions, ENTC (0x51), SORC (0x52), SYS (0x53) : canaux 0 (nombres), 1 (console en texte), 2 et suivants (fichiers, ouverts par la machine hôte). Ajoutées à Python et Rust (fichiers compris), et aux deux machines JavaScript (console seulement). Corpus porté à 470 programmes, dont un arbre binaire sur le tas et une liste de textes écrite sur la console : 0 écart sur les quatre machines. Le format du corpus ajoute « |T: » suivi du texte de la console quand il y en a.
- **Vérifié** : 67 tests du langage (dont 4 erreurs nouvelles sur les références) ; code machine inchangé pour les programmes existants (seules les fonctions nouvelles du prélude sont ajoutées, à la fin, pour ne pas décaler les lignes du débogueur).
- **Prochaine étape** : le multicœur de la machine Rust, puis le compilateur écrit en vtx (noyau d'abord).
- **Allègement** (remarque de l'utilisateur : « c'est lourd ») : construction directe `Noeud { valeur: 7, gauche: Noeud { valeur: 2 } }`, type déduit (`soit n = …` sans annotation), champs non nommés à `nul` (un bloc neuf est déjà à zéro, `n.gauche = nul` était inutile).
- **Noyau immuable** (décision de l'utilisateur) : le mot du cube et ses quits, la logique à quatre valeurs, les segments et la partition ne seront jamais retirés ; inscrit en tête de `vtx-0-5-autonomie.md`.

### Machine Rust multicœur (vrais cœurs, `multicoeur/`)

- **Principe** : le compilateur exporte, avec les mots, la table des accords (`vtx.py exporter prog.vtx [entrées]` : « mots;entrées;table »), c'est-à-dire pour chaque accord l'adresse où il commence et celle où il finit, et pour chaque mesure l'adresse de début et de fin de chaque tâche. Quand la machine Rust arrive au début d'un accord, elle joue ses mesures l'une après l'autre ; les tâches d'une mesure partent sur des fils d'exécution (les cylindres), qui se partagent la mémoire. Chaque fil a ses registres et sa propre pile (copie du cadre courant : variables locales et arguments, dans une zone de l'étage 0 à partir de 0x400000). C'est sûr parce que le compilateur a prouvé que les tâches d'une mesure n'écrivent pas les mêmes cases ; les sorties sont remises dans l'ordre des tâches.
- **Cylindres** : par défaut les cœurs de la machine moins un (laissé au système), ou `vtx-spu lancer FICHIER MAX_PAS CYLINDRES`.
- **Piège corrigé** : la première tâche d'un accord commence à l'adresse de l'accord (et une boucle de la tâche peut y revenir) ; la machine relançait l'accord à l'infini (dépassement de pile). La marque de l'accord en cours est maintenant ignorée.
- **Vérifié** (`multicoeur/test_multicoeur.py`) : programmes aléatoires en segments et cumulants, sorties (dont une somme de contrôle de chaque étage) identiques à l'émulateur Python sur 1, 2 et 3 cylindres ; orchestre et ombre identiques. Corpus : 470 programmes, 0 écart (le corpus reste joué en séquence). Vitesse en séquence inchangée (environ 390 millions d'instructions par seconde).
- **Mesure réelle** (2 cœurs dans l'environnement de travail) : rendu de l'ombre 256³ en entier, 5,50 s sur 1 cylindre, **3,33 s sur 2 (×1,65)** ; avec l'ombre précalculée, 4,27 s → 2,77 s (×1,54). Le gain n'atteint pas 2 : la génération du volume et une partie du travail restent en séquence. Sur 4 cœurs (3 cylindres par défaut), le gain devrait monter vers ×2,3 à ×2,6 : c'est une estimation à mesurer.
- **Limite** : le feu de camp n'en profite pas encore, car son analyse « à la demande » écrit l'ombre quaternaire pendant le rendu ; le compilateur ne peut donc pas prouver les pixels indépendants. À reprendre avec la logique à quatre valeurs (une écriture qui ne fait que passer de « inconnu » à une valeur sûre).

### vtx 0.5i : la forge (vtx en code natif) et le labyrinthe tout en vtx

- **Décision** (de l'utilisateur) : « Il faut du natif, Vercintorix mérite d'être natif. » Trois voies proposées (vtx → Rust pour la vitesse, générateur x86-64 propre pour l'autonomie, les deux) : choisie, **la vitesse d'abord** (vtx → Rust, optimisé par rustc).
- **Constat d'abord** : traduire les mots du SPU (`vtx traduire`) bute sur la convention du SPU (variables dans le cadre, arguments empilés), que LLVM ne peut pas défaire ; une traduction fonction par fonction des mots a été essayée et retirée (plus lente).
- **La forge** (`forge/forge.py`, prototype en Python) part de l'arbre typé de vtx.py : une fonction Rust par fonction vtx, une variable Rust par variable. Le sens exact du SPU est gardé opération par opération. La machine autour est faite des fichiers de vtx-rs eux-mêmes, sortis pour cela de main.rs et gobatix.rs : `memoire.rs` (étages, cubes, cubes sur disque), `sortie.rs` (les sorties de Gobatix), avec `miroir.rs`, `gif.rs`, `hote.rs`.
- **Ramasse-miettes** : une fonction qui peut ramasser (de près ou de loin) a un cadre dans la pile du SPU, où ses variables et les valeurs en cours sont recopiées avant chaque appel qui peut ramasser ; les autres n'ont rien. Le ramasse-miettes étant conservateur, la taille du tas après une purge peut différer de quelques blocs (pile différente) ; les valeurs, non.
- **Flottants purs** : une variable flottante dont les bits ne sont jamais regardés vit comme flottant de la machine (pas de NaN unique à chaque opération). Une erreur de l'analyse (les tâches d'un accord n'étaient pas parcourues) a été attrapée par le garde-fou de la forge, qui refuse plutôt que de se tromper.
- **Vérifié** : 3 267 programmes (exemples, programmes des tests de types avec leurs entrées, programmes au hasard) : sorties, texte et mémoire identiques au SPU émulé. Gobatix : peindre, cube_tournant, cube_chromatique et le labyrinthe, même GIF octet pour octet.
- **Mesures** : de 0,4 à 2 fois le temps du C (adn 2,3 fois plus rapide que le C écrit naturellement) ; le labyrinthe : 13,3 ms par image émulé, 0,45 traduit, 0,15 forgé (`docs/archives/vtx-forge.md`).
- **Le labyrinthe tout en vtx** (`jeu3/labyrinthe.vtx`) : boucle, clavier, souris, horloge, tableau de bord ; l'image vit dans un cube à elle (l'étage 1 s'accorde sur le cube 12 le temps de peindre et présenter).
- **Horloge des images** : sous `--gif`, `--images` ou `--scenario`, `horloge()` compte le temps des images présentées : une partie se rejoue à l'identique sur toutes les machines.
- **Suite** : porter la forge dans vtxc (même texte Rust que forge.py), pour que `vtx forger` n'ait besoin que de rustc ; puis le SPU-64 ; le générateur x86-64 propre viendra après, comparé à la forge.

### Le chemin, le point de matière et la triangulation (25 octobre, réflexion en cours)

**Décisions et propositions de l'utilisateur**
- **Le 128 bits devient le standard moyen**, le 64 la configuration minimale ; le 32 est gelé, gardé pour la rétro-ingénierie des programmes écrits dans d'autres langages (avec son corpus de conformité). Les méthodes du 64 s'inscrivent dans le 128. Noms à fixer : par bits par voie (8, 16, 32, 64), ou 4×8, 4×16, 4×32, 4×64 (proposé par Claude, pour ne pas confondre avec les noms actuels).
- **L'écriture hex est gardée** : elle ne coûte rien à la machine (le compilateur la lit une fois ; seuls les bits sont rangés). Le chemin reste intact.
- **Fini le RGB(A), place au cumul des couleurs avec la matière** : le mot n'est plus seulement une couleur, c'est un *point de matière* : la couleur cumulée (le cube RGB, ce que la matière absorbe et renvoie), et la profondeur, la transparence, le reflet, la luminosité (l'émission)… On ne comprime plus : on étend le mot avec ce que le programme irait chercher ailleurs, et on accélère (une seule lecture, quatre voies calculées ensemble dans un registre vectoriel de 128 bits).
- **Respecter le chemin dans tout le fonctionnement** : les adresses, l'intégration des données, tout passe par le cube d'abord ; l'ADN vient après.

**Le chemin, pour toute chose** (à compléter et corriger)

| Étape | Ce que c'est | Exemples |
|---|---|---|
| Cube | tout est un point : une **place** (l'adresse, ses coordonnées dans le cube) et un **contenu** (couleur et matière) ; un compteur est un pas le long d'un axe | `#RRGGBB` d'une adresse ; un pixel ; une valeur |
| Hex | l'écriture exacte du point, pour l'humain ; aucun coût à l'exécution ; **une adresse** : une case du cube (le créateur, 18 novembre : « le Hex est une adresse, le cube est l'ensemble de plusieurs adresses ; on choisit le cube, puis on trouve l'information avec l'adresse ») | `#A000C90F_…` |
| ADN | la forme rangée et transmise, ce qui dure : le programme compilé (les mots), les cubes sur disque avec leur anti-cube et leur ombre | `cube-1-42.cub`, les mots du SPU |
| ARN | la copie transcrite pour agir, ce qui s'exécute : la forge transcrit l'ADN du programme en ARN natif | le programme forgé |
| Programme | ce qui agit ; ses résultats redeviennent des points du cube (chemin inverse) | sorties, images, cubes écrits |

**Proposition pour le point de matière en 4×32** (Claude, à discuter) : trois voies de 32 bits pour la couleur (le cube chromatique, avec la précision du HDR) ; la quatrième voie, la matière, en quatre quarts de 8 bits (transparence, profondeur de transparence, reflet, rugosité ; la luminosité pour le feu reste à placer). Base physique : la lumière qui touche une matière est absorbée, transmise ou réfléchie, et les trois parts font toujours le tout (conservation de l'énergie) ; la profondeur de transparence est la distance où la lumière s'éteint dans la matière (Beer-Lambert).

**La triangulation** (idée de l'utilisateur) : un reflet, une illumination, et l'ombre en dessous référencent chaque colonne du cube sous trois angles : une triangulation. De quoi fiabiliser la recherche d'un hex, et traiter tout ce sur quoi on s'est cassé la tête : l'ordre, la perte, l'erreur. Avec l'alignement du code entre ces repères.
- Ce qui existe déjà : l'ombre (une projection : neuf ou exclusifs par colonne, localise et corrige un mot) et le miroir inversé (une copie par symétrie centrale).
- Ce que la triangulation ajoute : trois projections sous trois angles différents. Deux projections se croisent en un seul point : la place d'une erreur est trouvée par intersection ; la troisième confirme, et permet d'en traiter plusieurs. Une projection droite ne voit pas deux mots échangés dans une même colonne ; une projection en biais les voit : l'ordre devient vérifiable. C'est le principe de la tomographie (reconstruire un volume à partir de ses projections) et des codes à projections discrètes (transformée Mojette), qui servent à reconstruire des données perdues.
- **Précision de l'utilisateur** : pas d'angles géométriques. Comme le spectre passe d'une couleur à l'autre, les spécificités de la matière se rangent en colonnes, aux ruptures de la matière : le vert ne passe pas seulement vers le bleu, il passe par vert rugueux, vert (toute la palette du vert), vert reflet, vert lumineux…, puis bleu transparent, bleu rugueux… On obtient un **quadrillage de colonnes** (la teinte le long du spectre, la matière à chaque rupture). **Seule l'ombre est extérieure au cube.**
- Lecture de Claude : la place d'un mot dit ce qu'il est (sa teinte, sa matière), comme la place d'un élément dans le tableau de Mendeleïev dit ses propriétés. Trois témoins indépendants : la colonne (la place dans le spectre et la matière), le contenu (ce que le mot affirme être), l'ombre (au-dehors). Un mot rangé dans la mauvaise colonne contredit sa place : l'erreur, la perte ou le désordre se voient.
- À préciser : comment ranger les trois dimensions de la couleur (teinte, saturation, luminosité) et les propriétés de la matière sur les trois axes du cube ; l'ordre des propriétés à chaque rupture ; ce que l'ombre additionne (ou exclusif, somme, somme pondérée).
- **Règle retenue (utilisateur)** : la couleur glisse sans arrêt d'une teinte à la suivante, et la matière s'intègre *entre* deux couleurs, toujours dans le même ordre : **reflet, lumière, transparence, profondeur, rugosité**. Le cube n'a pas d'axes pour l'utilisateur : c'est un spectre de couleur dans lequel on ajoute les matières (vision graphique et physique) ; la position numérique n'est qu'une carte. Proposé par Claude : numéroter les places par un fil qui ne va que d'une place à sa voisine (courbe de Hilbert), pour que la carte ne crée pas de fausses ruptures.
- **Le blanc et le noir sont indispensables (utilisateur)** : ce sont les deux pôles, hors du spectre ; la ligne des gris les joint. Le blanc : toute la lumière renvoyée (lumière et reflet purs) ; le noir : toute la lumière absorbée (profondeur absolue). Le spectre et ses matières tournent autour de l'axe des gris, en spirale du noir au blanc (un tour par luminosité). L'anti-cube (symétrie par le gris du centre) envoie le blanc sur le noir et chaque couleur sur sa complémentaire. Exemple dessiné : `docs/figures/cube_globe_matiere.png` (et son programme).
- **Décision (utilisateur)** : le cube chromatique reste inchangé : chaque point à sa place (R, V, B), le noir et le blanc aux coins opposés, **la diagonale des gris du noir au blanc** ; la matière s'ajoute à chaque point, dans le même mot. Indispensable pour exploiter le cube avec l'IA (un point = un vecteur de huit nombres : R, V, B, reflet, lumière, transparence, profondeur, rugosité ; la distance dans le cube a un sens) et pour la suite. La règle « la matière entre les couleurs » devient une façon de parcourir le cube, pas de le ranger. Figure : `docs/figures/cube_diagonale.png`.
- **Le mot de 128 bits** (proposé) : 96 bits de couleur (3 × 32 : 79 228 162 514 264 337 593 543 950 336 couleurs), 30 bits de matière (5 × 6 : 1 073 741 824 matières, 64 degrés chacune), 2 bits d'état (un quit de Belnap). 64 bits : 3 × 16 de couleur (281 474 976 710 656 couleurs), 5 × 3 de matière, 1 bit d'état. 32 bits : la rétro-ingénierie (RGBA).
- **Remarque de l'utilisateur** : la répartition des reflets et de la lumière dans le cube ; de là, retravailler la compression, la répartition et la fiabilité.
- **Décisions du 25 octobre (midi)** sur la conception du SPU-128 (`docs/archives/vtx-spu128-conception.md`) : la voie de matière en état + cinq codons (le mot garde ses 32 chiffres hex) ; l'adresse du SPU-64 élargie ; l'entier par défaut de 64 bits pour la rapidité, le 128 au choix ; deux instructions par mot ; un nom gaulois par machine (proposés : Senos, Dunon, Lugus, Albios).

### Lugus, le compilateur : premier temps (25 octobre, après-midi)

**Décisions et idées de l'utilisateur**
- **La transparence** : une couleur écrite (`#FF8000`) part avec la transparence entièrement à 1 ; comme en spectrométrie, la valeur évolue ensuite, mais selon les points fixés par la construction du cube, indépendamment de chaque couleur.
- **Le miroir segmenté** : l'anti-cube (le miroir inversé) est gardé, mais coupé en segments, chacun avec son ombre. Seuls les segments modifiés sont reflétés de nouveau ; on choisit segment par segment ce qui est reflété (le code, l'ADN) et ce que la triangulation seule protège (les images) ; une avarie se répare dans son segment. Réflexion de Claude à partir de là : les deux ne s'opposent pas. Le miroir inversé est la force (une copie entière, à l'envers : il répare tout, même un mot perdu, pour le double de la place) ; la triangulation est la finesse (trois petits témoins par colonne : elle trouve la colonne abîmée et corrige une petite avarie pour beaucoup moins de place). Le reflet peut suivre l'écriture, une patrouille relire pendant que la machine attend. À faire à l'étape de la fiabilité.

**L'adresse courte** (correction de la spécification de Lugus, avant le compilateur) : l'entier par défaut a 64 bits, et le langage calcule les adresses avec des entiers (`@[t + 1 + i]`, le tas, les textes, le ramasse-miettes). Un mot dont les 64 bits hauts sont nuls est donc lu comme l'adresse du SPU-64 (étage 63-62, fréquence 47-24, `#RRGGBB`) : la même case que l'adresse longue de même fréquence. La largeur s'applique à tout (LDIS.64, ETG.64 qui pose l'étage dans les bits 63-62, LDQ.64 à 32 quits par mot, GDOT.64 sur des voies de 16 bits). Deux machines mises à jour, 6 000 programmes au hasard identiques, corpus refait.

**vtx128, premier temps** : le langage du SPU-64 tel quel sur Lugus. Le générateur de vtx64 écrit son assembleur, traduit instruction par instruction (ADD → ADD.64, SADD → FADD.32, STOF → FCONV.64…). La suite de vtx64 passe (88 sur 88), comme les tests de types, la bibliothèque mathématique et l'accord des deux machines ; 348 programmes (la suite, les exemples, des programmes au hasard de tous les types) écrivent exactement les mêmes sorties sur le SPU-64 et sur Lugus. Le code tient en deux fois moins de mots (deux instructions par mot), pour le même nombre de pas.

**Deuxième temps** (à venir) : les types natifs de 128 bits. Le flottant de 128 bits devient le flottant par défaut, en une instruction (il est calculé aujourd'hui par le prélude, sur deux mots) ; l'entier_128 tient en un mot ; le point de matière et ses littéraux. Puis vtxc128, écrit en vtx, avec les mêmes mots.

### vtx128, deuxième temps : les types natifs (25 octobre, fin d'après-midi)

- **L'entier_128 et le flottant de 128 bits** tiennent dans un mot et sont calculés par la machine (FADD, FCMP, FCONV… à toute la largeur) : mêmes résultats que la référence exacte, environ 140 fois moins d'instructions qu'avec le prélude. `sortie()` d'un nombre de 128 bits écrit un mot (au lieu de deux) ; la division d'un entier_128 par zéro suit la machine (quotient tout à un).
- **Le point de matière** : le type `point`. `#RRGGBB` donne 32 bits par voie (chaque octet × 16 843 009), la transparence entièrement à 1 et l'état vrai ; `#RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM` s'écrit tel quel. Champs `r v b` (les voies de 32 bits) et `etat reflet lumiere transparence profondeur rugosite` ; `point(r, v, b)` en octets, `point32(r, v, b)`, `matiere(r, v, b, reflet, lumiere, transparence, profondeur, rugosite)`, `melanger(a, b, poids)` (l'état par la fusion de Belnap), `antipoint(p)`, `avec_reflet(p, x)`… `avec_etat(p, l)`, `comme_point(bits)`, `bits(p)` ; afficher l'écrit en hex. Seuls `==` et `!=` s'appliquent à deux points : un point n'est pas un nombre.
- **Le flottant par défaut a 128 bits** : `1.5`, `flottant`, `flottant()`, `pi()` ; `1.5D` et `flottant_64` gardent le flottant de 64 bits, `1.5S` celui de 32. Les tableaux de flottants rangent des flottants de 128 bits.
- **La bibliothèque mathématique de 128 bits** : exponentielle, logarithme, sinus, cosinus, tangente, arc tangente (atan2), arc sinus, arc cosinus, puissance, plancher, plafond, choisies d'après le type de l'argument. Mesurées contre une référence à 80 chiffres : à moins de 3 ulps de 112 bits. Leçon du quaternaire : multiplier par 2 n'est exact qu'une fois sur deux (la mantisse est en base 4), par 4 toujours ; la réduction de l'exponentielle se fait donc par ln 4, le logarithme sépare les puissances de 4, et l'arc tangente finit par × 4. Puissance : jusqu'à une trentaine d'ulps quand |y log x| est grand (l'erreur du logarithme multipliée) ; à reprendre avec un logarithme en deux parties.
- **Le langage du SPU-64 reste disponible sur Lugus** (`COMPAT_64`) : les 348 programmes de comparaison et toute la suite de vtx64 passent toujours.
- **Suite** : vtxc128, le compilateur écrit en vtx, qui doit donner les mêmes mots.

### vtxc128, la forge de Lugus, la puissance mesurée, Ogmios (25 octobre, soir)

- **vtxc128** : le compilateur écrit en vtx pour Lugus donne exactement les mêmes mots que vtx128.py (138 compilations
  de la suite, des programmes au hasard) et se compile lui-même (point fixe, 158 969 mots optimisés). `lugus PROG.vtx`
  compile et lance sans Python. Sa table des lignes (le pas à pas) est désormais en demi-mots, le pc de Lugus.
- **La forge de Lugus** (`forge/forge128.py`) : l'arbre du programme écrit en Rust sur des u128, avec la mémoire, le brin,
  les cubes sur disque et les services de Lugus (`noyau_forge128.rs`), puis rustc. Les programmes forgés rendent les
  mêmes sorties, le même texte et la même mémoire finale que Lugus émulé (la suite, dans les deux langages, et des
  programmes au hasard : 168 puis 104 programmes, aucun écart ; les boucles sans fin du générateur sont écartées).
- **Les flottants quaternaires plus vite** : addition et multiplication de 128 bits en u128, les bits perdus résumés
  en un bit collé (même arrondi, vérifié contre les fractions exactes sur 1 400 000 opérations choisies pour piéger
  l'arrondi : écarts d'exposant, annulations, sous-normaux).
- **La mesure** (`mesures/mesurer128.py`, médiane de cinq lancements) : sur les entiers, Lugus forgé prend de 0,7 à 4,2 fois
  le temps du C (adn plus vite que le C, tri 2,0, fib 3,4, crible 4,2). Le crible range 5 millions de mots de 16 octets : 0,160 s, contre 0,150 s pour le
  même Rust écrit sur des u128 : la forge est à 7 % du plancher, le reste est la place du mot. Mandelbrot en flottant
  quaternaire de 128 bits : 1,27 s, contre 1,10 s pour le C en __float128 (le binary128 logiciel de gcc) : 1,16 fois.
  Le flottant de 64 bits forgé (1,05 s) reste logiciel, loin du double matériel (0,021 s). Émulé, Lugus prend environ
  1,6 fois le temps du SPU-64 émulé.
- Honnêtement : la conception visait « dix à cinquante instructions par opération flottante » ; la multiplication en fait
  encore environ 150 (mesuré). Le quaternaire n'a pas de matériel : il ne rattrapera le double que dans un circuit.
- **Ogmios sur Lugus** : troisième machine (menu Exécuter, Ctrl+M passe SPU-64 → Lugus → SPU-32, « machine 128 » au
  terminal, `// machine : lugus` en tête du fichier, le dossier `exemples128`). F5 compile avec vtxc128 et exécute, la
  console passe par le terminal, Maj+F5 arrête ; le pas à pas (F7, F8, F9, F5) avec les registres de 128 bits en quatre
  voies ; le cube montre les points de matière en points de 32 bits, **la transparence en alpha** ; le clic et « mot »
  décodent la vraie valeur (couleurs, les six codons de la matière, demi-instructions, flottant, Belnap) ; Gobatix
  montre l'image d'un programme qui dessine en points de matière. `vtx-spu essai-pas128` vérifie tout cela sans fenêtre.

### Les noms gaulois adoptés (31 octobre)

- **Senos** (l'ancien) pour le SPU-32, **Dunon** (la forteresse) pour le SPU-64, **Lugus** (la lumière) pour le SPU-128 :
  dans Ogmios (titre, menu, bouton, terminal : `machine senos|dunon|lugus`, `// machine : dunon` en tête d'un
  programme). Albios (le monde lumineux) reste réservé au SPU-256.
- La chimie de Vercintorix (`docs/vtx-chimie.md`) : la liaison est la donnée, les atomes sont le code, le cube est le
  support, Fischer l'indexation, la surface façon Blueprint la syntaxe ; l'épissage là où la mesure le montre utile.
- Avis de Claude, demandé : la densité est la voie prouvée (le crible en quits égale le C) ; le flottant quaternaire
  restera plus lent que le matériel binaire tant qu'il n'existe pas de processeur quaternaire. Méthode retenue : une
  idée, un essai chiffré. Dans l'ordre : la forge range chaque tableau selon ce qu'on y écrit (adaptation automatique),
  les pages fixées sans vérification du brin, les flottants calculés par le matériel, les carreaux sp2, la surface.
- **Essai 1, l'adaptation automatique** (31 octobre) : la forge range un tableau que seul son nom touche dans un tableau
  serré, du plus petit type qui tient ce qu'on y écrit, et le recopie dans le cube à la fin (même mémoire que Lugus
  émulé). Crible : 0,165 → 0,056 s (1,8 fois le C au lieu de 4,2) ; tri : 0,106 → 0,064 s (1,4 fois le C, plus vite que
  le SPU-32 forgé). Limite : un tableau dont l'étage est aussi touché par `@` ou par le tas reste dans le cube. Les liaisons
  écrites (la chimie) lèveraient cette limite : elles disent d'avance qui touche quoi.
- **Essai 2, les gaz nobles** : aucun gain mesurable (la vérification du brin ne coûte déjà qu'aux pages qui en portent
  un) ; rien à changer.
- **Essai 3, les flottants de 32 et 64 bits par le matériel** : mêmes bits que le calcul logiciel ; Mandelbrot en 64 bits
  −12 % seulement (la conversion et l'arrondi sur la grille à chaque opération). Un défaut (l'infini pris pour un zéro)
  vu par la suite de vtx128, corrigé ; le banc d'essai des flottants refait (l'ancien fabriquait des nombres mal formés).
- **La paillasse** : la maquette de la surface (atomes, liaisons, vagues, Belnap, le Hex et le vtx équivalent).
- **Bilan** : `docs/archives/vtx-bilan-lugus.md` (ajouts, retraits, mesures de Fibonacci à l'ADN dans onze façons de faire tourner
  les cinq programmes) ; `verifier.py` : tout est conforme.

