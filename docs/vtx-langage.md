# Vercintorix (vtx) : référence du langage (version 0.961)

Cette référence décrit le langage tel que le comprennent les deux compilateurs de **Lugus** (`vtx128.py`, la référence en
Python, et `vtxc128`, écrit en vtx et embarqué dans `lugus`, Ogmios et les exécutables). Ils donnent les mêmes mots, et
tout ce qui est décrit ici est vérifié par `verifier.py` et l'épreuve d'Alésia. **Dunon** est une ligne en tête de
programme (`dunon;`) : les entiers y ont 64 bits. Les machines de 32 et de 64 bits (Senos, l'ancien Dunon) ont été retirées dans la 0.9. Les limites
connues sont listées à la fin, honnêtement.

*Remplace la « référence 0.4 » (écrite pour le SPU-32 : entier de 32 bits, flottant binary32), qui ne décrivait plus la
machine depuis le 25 octobre. Le journal de chaque ajout est dans `docs/vtx-reactions.md`.*

## 1. Principes

- **Gravé, immuable : le cube chromatique, le quaternaire, l'ADN et l'ARN.** La mémoire est le cube des couleurs. Le mot
  de Lugus a 128 bits : un **point de matière** `#RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM` (trois couleurs de 32 bits et la
  matière), 32 chiffres hex, **64 quits**, 64 bases d'ADN (A = 0, C = 1, G = 2, T/U = 3 ; l'ARN écrit U). Une nouveauté
  qui ne respecte pas ces trois lectures n'entre pas.
- **La logique de Belnap au cœur** : inconnu 0 (aucune preuve), faux 1, vrai 2, variable 3 (le oui et le non à la fois).
  Un logique ne sert jamais de condition de `si` : on écrit `selon`, qui traite les quatre cas (section 6 bis).
- **L'entier par défaut a 128 bits** (`0 - 1` vaut −1 sur tout le mot) ; **le flottant par défaut est le flottant
  quaternaire de 128 bits** (`1.5`). `dunon;` en tête d'un programme le fait compter en 64 bits (le graphique, Taranis) : l'entier et le flottant
  (`1.5`, `flottant`, `flottant[]`) ont alors 64 bits, dans les deux compilateurs (0.939).
- Les mots-clés sont en français ; les identifiants peuvent porter des accents.
- Deux compilateurs, les mêmes mots ; les promesses (`touche`, `exige`, `garantit`) sont vérifiées par la machine ; ce
  qui n'est pas su est dit inconnu, jamais deviné (`docs/vtx-carnet.md`, section 1 bis : les fondements).

## 2. Éléments lexicaux

**Commentaires** : `// jusqu'à la fin de la ligne`.

**Mots-clés** : `fonction soit si sinon tantque retour constante pour dans donnees arrêter continuer hypothèse annuler
valider selon`, et à leur place `structure`, `tableau`, `de`, `par`, `importer`, `reaction`, `cube` (0.845), `dunon`.

**Alias** : `et` `ou` `non` pour `&&` `||` `!` ; `entree` pour `entrée` ; `données` pour `donnees` ; `arreter` pour
`arrêter` ; `hypothese` pour `hypothèse`.

**Constantes prédéfinies** : `vrai`, `faux`, `inconnu`, `variable` (des logiques, ou 1 et 0 là où un entier est attendu),
`nul`, `CPU` (0), `GPU` (1), `PARTAGE` (2), `DISQUE` (3).

| Littéral | Exemple | Type et valeur |
|---|---|---|
| Décimal | `1_000` | entier (128 bits) |
| Hexadécimal | `0xFF` | entier |
| Base 4 | `0q0123` | entier (un chiffre par quit) |
| 128 bits écrit | `5LL` | `entier_128` (alias `petuar`) |
| Couleur | `#3A7F1C` | un point de matière : la couleur, la matière par défaut (état vrai, transparence à 1) |
| Point de matière | `#FF000000_80000000_00000000_80000FC0` | les 128 bits tels quels |
| ADN | `adn"GATTACA"` | entier : A = 0, C = 1, G = 2, T = U = 3, la première lettre au poids fort (jusqu'à 64 lettres) |
| Flottant | `1.5`, `2e3`, `2.5e-3000` | la largeur de sa place (section 37) ; seul : quaternaire de 128 bits (`flottant_petuar`), lu exactement |
| Flottant de 128 bits | `1.5Q` | `flottant_petuar`, dit exprès |
| Flottant de 64 bits | `1.5D` | `flottant_64` (quaternaire) |
| Caractère, texte | `'é'`, `"Bonjour"` | son numéro Unicode ; un texte |

## 3. Types et conversions

| Type | Taille | Arithmétique | Remarque |
|---|---|---|---|
| `entier` | 128 bits | modulo 2^128 ; compte son signe partout (0.949, section 38) ; `>>` glisse les bits, `.>>` le nombre | le défaut ; un diviseur nul arrête le programme (0.950, section 39) |
| `entier_128`, `petuar` | 128 bits | comme `entier` | écrit `5LL` |
| `relatif` (`entier_relatif`) | comme `entier` | le même, et `>>` compte aussi le signe ; il le garde dans un fichier écrit avec `hex;` | 0.874 |
| `flottant` (`flottant_petuar`) | 128 bits | quaternaire : état de Belnap, exposant en base 4, 56 quits de mantisse (111 à 112 bits) | le défaut |
| `flottant_64` | 64 bits | quaternaire, 26 quits (51 à 52 bits) | suffixe `D` |
| `logique` | un quit | Belnap | section 6 bis |
| `texte` | une adresse | | section 6 ter |
| `point` (`point_de_matiere`) | 128 bits | `p.r`, `p.v`, `p.b` (32 bits), `p.etat`, `p.reflet`, `p.lumiere`… | le mot du cube |
| structures, tableaux, dictionnaires | des adresses | | sections 6, 8 |

**Quel nombre à virgule ?** `flottant` garde 33 chiffres, et le calcul est fait pas à pas : c'est le plus lent. `flottant_64` (`1.5D`) en garde
15, assez pour un jeu, une image ou un son ; depuis la 0.946 son chemin rapide (le processeur fait l'opération, vtx remet le résultat sur la
grille en base 4) sert à tous les programmes, avec ou sans `dunon;`. Mandelbrot, 400 × 400 : 0,64 s en `flottant`, 0,19 s en
`flottant_64` (0,49 s à la 0.945), les mêmes bits. Depuis la 0.947, les tableaux aussi ont leur largeur : `flottant_64[]`
(section 37).

**Plus de nombres de 32 bits (0.948).** vtx compte en 128 bits, ou en 64. `entier_32`, `flottant_32`, `5S` et `1.5S` sont refusés, et le message
dit quoi écrire. Ils ne servaient plus : dans un tableau, un `flottant_32` allait à la même vitesse qu'un `flottant_64`, avec 6 chiffres au lieu
de 15. Ce que les autres demandent en 32 bits (une couleur d'image, un fichier `.glb` ou `.stl`, la carte graphique) se traduit à la sortie.

**`entier_64`** (ou `long`) : sur Lugus (0.859n), un vrai entier de 64 bits, rangé sans signe et coupé à 64 bits à
chaque calcul (section 14). Avec `dunon;`, c'est l'entier.

**`relatif`** (0.874) : l'entier signé, dit exprès. Depuis la 0.949 l'entier ordinaire compte lui aussi son signe (section 38) ; le
relatif y ajoute le décalage (`>>`), et sert dans un fichier écrit avec `hex;`, où les autres entiers n'ont pas de signe :

```
fonction ecart(a: relatif, b: relatif): relatif { retour a - b; }
fonction principal() {
    soit x: relatif = -5;
    si x < 0 { afficher(x / 2, x % 3, x >> 1); }      // -2 -2 -3
    soit d = ecart(3, 10);                            // d est relatif : il vient d'une fonction relative
    pour i dans d..2 { … }                            // de -7 à 1
}
```

Est relatif : une variable, un paramètre ou une fonction écrits `relatif` ; un `soit` posé d'un calcul (`+ - * / % <<
>>`) où entre un relatif, ou de l'appel d'une fonction relative ; la variable d'une boucle `pour` dont une borne est
relative. `min` et `max` d'un relatif sont signés, `abs` l'était déjà ; `afficher` et `texte` écrivent le signe (comme
pour tout entier). Le relatif est un nom posé sur l'entier : une passe du compilateur
(`typer_relatifs`) change les opérateurs avant la génération, et Lugus, la forge et le code machine donnent les mêmes
sorties. Depuis la 0.948, un relatif garde son signe en devenant flottant, et se mêle aux flottants : `r < 1.0`, `r / 2.0`. Depuis
la 0.936 : un champ de structure `relatif` et les tableaux de relatifs (`relatif[]`), section 17 ; et
vtx128.py connaît le relatif (les mêmes mots que vtxc128).

**Les flottants quaternaires.** *Inconnu* : le nombre n'a pas été calculé (une mémoire jamais écrite est inconnue).
*Variable* : contradiction (`0/0`, ∞ − ∞, 0 × ∞, racine d'un négatif) ; l'IEEE confond ces deux cas dans un seul NaN.
Dans un calcul, variable l'emporte sur inconnu, inconnu sur un nombre ; une comparaison avec un état inconnu ou variable
est fausse dans les deux sens. Un flottant ne sert pas de condition : on le compare, ou on demande `etat(x)`, un
`logique` : `selon etat(x) { vrai { } faux { } inconnu { } variable { } }`. Le prix honnête : sans bit caché en base 4, un
ou deux bits de précision de moins que l'IEEE ; et `0.1` s'écrit en base 4 comme en binaire, pas exactement (il
s'affiche « 0.1 », le décimal le plus court qui redonne la même valeur). L'IEEE reste pour l'échange : `vers_ieee64`,
`de_ieee64`, `vers_ieee128`, `de_ieee128`.

**Conversions.** Aucune n'est implicite entre types différents, sauf un entier mêlé à un flottant (il devient flottant)
et un type étroit qui s'élargit ; chaque mélange refusé nomme la fonction à utiliser : `entier(x)` (tronqué vers zéro,
saturé), `arrondi(x)`, `flottant(x)`, `flottant_64(x)`, `entier_64(x)`, `entier_petuar(x)`,
`flottant_petuar(x)`, `logique(x)` (0 donne faux, le reste vrai), `comme_logique(x)` (le code 0 à 3), `bits(x)` (les bits
d'un flottant, comme entier), `comme_flottant(x)`.

**Un entier devient flottant tel qu'il s'affiche, avec son signe (0.948).** `soit n = 2 - 5;` s'affiche -3, et `n * 0.5` vaut -1.5 (avant :
un nombre immense, sans un mot) ; de même `flottant(n)`, un entier donné à un paramètre `flottant`, rangé dans un `flottant[]`. Seul
`entier_64`, sur Lugus, reste sans signe, comme il s'affiche. `racine(9)`, `sinus(2)`, `puissance(2, -1)` : un entier donné à la bibliothèque
mathématique y entre comme un `flottant`, avec tous ses chiffres (avant : 15 seulement, et `racine(9)` était refusé en code machine).

**Trois lectures d'une valeur** : `texte_cube(w)` (`#…`), `texte_adn(w)` (64 bases, le quit 63 d'abord), `texte_arn(w)`
(la même avec U) ; `ecrire_hexa` écrit 16 chiffres si le nombre tient en 64 bits, 32 sinon.

## 4. Expressions

Priorités, de la plus faible à la plus forte (comme en Rust, le bit à bit lie plus fort que les comparaisons) :

| Niveau | Opérateurs |
|---|---|
| 1 | `\|\|` (court-circuit) |
| 2 | `&&` (court-circuit) |
| 3 | `==` `!=` `<` `<=` `>` `>=` `.<` `.<=` `.>` `.>=` |
| 4 | `\|` |
| 5 | `^` |
| 6 | `&` |
| 7 | `<<` `>>` `<<q` `>>q` (décalage d'un quit, soit 2 bits) `.>>` (décalage arithmétique) |
| 8 | `+` `-` |
| 9 | `*` `/` `%` `./` `.%` |
| 10 | unaires `-` `~` `!` |
| 11 | accès : `.r` `.v` `.b` `.a` (voies du mot), `.q(i)` (quit i), appels `f(…)`, mémoire `@e[a]` et `@(e)[a]`, tableaux `t[i]` et `t[i].champ` |

Selon le type : `%`, `&`, `|`, `^`, `~` et les décalages ne s'appliquent pas aux flottants ; les voies et les quits s'appliquent aux entiers. Dans une condition, un flottant est vrai s'il n'est pas ±0, un long s'il n'est pas nul. Une comparaison rend 0 ou 1.

## 5. Instructions

```
soit x = 3;                    // type déduit de la valeur
soit v: flottant = 0;          // type déclaré, la valeur est convertie
x = x + 1;
@2[10] = x;                    // écriture dans l'étage 2
@(e)[a] = x;                   // étage calculé
t[i].x = 5;                    // case de tableau, champ de structure
si c { … } sinon si d { … } sinon { … }
tantque c { … }
pour i dans 0..10 { … }        // borne haute exclue, pas de 1
pour i dans 0..10 par 3 { … }
pour i dans 0..4096 en segments { … }     // découpée en 12 segments (6 cylindres x 2 temps), joués ensemble s'ils sont indépendants
pour i dans 0..4096 en 18 segments { … }  // 6 cylindres x 3 temps ; au plus 18, arrondi au multiple de 6
pour i dans 0..4096 en segments cumulant histo { histo[g] = histo[g] + 1; }  // une copie de histo par segment
arrêter;  continuer;
retour v;
hypothèse { …  annuler;  …  valider; … }
supposons x parmi [a, b, c] { …  ecarter;  …  noter n; … } retenir r;
```

**Appels en série** (0.5) : une suite d'appels à la même fonction s'écrit une fois. Le nom et les premiers arguments, puis « : » et les valeurs, séparées par des virgules ; le « ; » ferme la série.

```
ajouter(l): 1, 2, x * 3;               // ajouter(l, 1); ajouter(l, 2); ajouter(l, x * 3);
afficher(): "résultat : ", r;          // afficher("résultat : "); afficher(r);
ecrire_texte(c): "x = ", texte(x),
                 "\n";                 // la série peut tenir sur plusieurs lignes
```

C'est une écriture, pas une nouvelle instruction : les deux compilateurs de chaque machine réécrivent la série en appels ordinaires dès la lecture, avant tout le reste ; le code produit est celui des appels écrits à la main, mot pour mot (`tests/test_serie.py`). Chaque appel garde la ligne de sa valeur (le pas à pas s'y arrête). Une valeur peut contenir des virgules entre parenthèses, crochets ou accolades (`P { x: 1, y: 2 }`).

**Hypothèse** : les écritures mémoire écrites dans le bloc sont notées dans un journal ; `annuler;` les défait et sort du bloc ; `valider;` ou la fin du bloc les garde. Les blocs s'imbriquent. Les variables locales et les écritures faites par les fonctions appelées ne sont pas défaites ; `retour`, `arrêter` et `continuer` ne peuvent pas sortir d'une hypothèse ; l'étage 0 y est interdit.

**Les fonctions passées en valeur** (Lugus, 0.6w ; Dunon, 0.65, sans la promesse « touche » dans le type, et pas de valeur de 128 bits passée par valeur) : une fonction se nomme sans parenthèses ; elle se range dans une
variable, un tableau ou un champ de structure, se passe à une autre fonction, se rend ; on l'appelle par la variable qui
la porte.

```
fonction carre(x) { retour x * x; }
fonction plier(t, f, depart) {
    soit acc = depart;
    pour v dans t { acc = f(acc, v); }     // f est une valeur : l'appel passe par elle
    retour acc;
}
soit f = carre;                           // la valeur de carre
afficher(f(7), plier([1, 2, 3], plus, 0));
```

- Une valeur de fonction est un entier (l'adresse de sa molécule) : elle se range partout où va un entier.
- `f(…)` est un appel par valeur quand `f` est une variable (un paramètre, un soit, une boucle) et pas le nom d'une
  fonction ; un nom de fonction l'emporte toujours (une variable qui porterait le même nom qu'une fonction ne s'appelle
  pas : donnez-lui un autre nom). Le nombre d'arguments n'est pas vérifié à la compilation : il doit être celui de la
  fonction portée. Chaque argument est un mot (entier, texte, logique, flottant…) ; le résultat est un entier (pour un
  texte : `soit t: texte = f(x);`).
- Une fonction passée en valeur garde sa molécule (elle n'est pas recopiée en ligne), et la carte la montre « appelée
  par __appeler » (le trampoline : `PUSH R1` puis `RET`, aucune instruction nouvelle).
- **La promesse** : on ne sait pas d'avance qui un appel par valeur appelle ; le juge le compte pour le monde (le doute
  du côté prudent) : une fonction `touche rien` qui appelle par valeur est refusée.

**Le type d'une fonction** (Lugus, 0.6x) : `fonction(T1, T2): R` s'écrit partout où va un type (un paramètre, un `soit`,
le résultat d'une fonction, un champ). Sans `: R`, le résultat est un entier.

```
fonction appliquer(f: fonction(entier): entier, x) { retour f(x); }
fonction choisir(k): fonction(entier): entier { retour carre; }
soit g: fonction(flottant): flottant = moitie;
soit c: fonction(texte): texte = crier;
afficher(g(3), c("Par Toutatis"));          // 1.5 Par Toutatis !
```

- Une fonction nommée là où l'on attend un type de fonction doit l'avoir : « « plus » ne convient pas à
  fonction(entier): entier : elle est fonction(entier, entier): entier ».
- Un appel par une variable typée compte ses arguments (« « g » (fonction(entier): entier) attend 1 argument(s), pas 2 »),
  convertit chacun à son type (`g(3)` donne 3.0 à une fonction de flottants) et rend le type écrit (un texte reste un
  texte, à l'affichage aussi).
- Un entier se range dans une variable typée fonction (c'est une promesse de celui qui l'écrit), et une valeur de
  fonction va là où va un entier ; deux types de fonction différents ne se mélangent pas.
- Sans type écrit, rien ne change : l'appel par valeur de 0.6w reste libre.
- **Un type de fonction dans un type de fonction** (0.849) : `fonction(h: fonction(fonction(entier): entier, entier): entier)`,
  vérifié comme les autres (`exemples128/fonctions_imbriquees.vtx`), sur Lugus et Dunon. La forge ne sait pas encore
  les fonctions passées en valeur.

**La promesse dans le type** (Lugus, 0.6y) : `fonction(entier): entier touche rien` (ou `lecture`, `memoire`). Seule une
fonction qui tient au moins cette promesse y entre (« « parler » ne convient pas à fonction(entier): entier touche rien :
elle ne promet rien »), ou une valeur d'un type qui promet autant ; un entier n'y entre pas (il ne dit pas ce que touche
la fonction qu'il désigne). En échange, le juge croit la promesse du type : une fonction `touche rien` peut appeler par
valeur une fonction promise `touche rien`.

```
fonction appliquer(f: fonction(entier): entier touche rien, x) touche rien { retour f(x); }
fonction voir(f: fonction(entier): entier touche lecture, x) touche lecture { retour f(x); }
```

Dans l'en-tête d'une fonction, `touche` après le type du résultat reste la promesse de la fonction elle-même
(`fonction choisir(k): fonction(entier): entier touche rien` promet que choisir ne touche rien ; le type rendu ne promet
rien). Dans les mots, chaque promesse a son trampoline (`__appeler_rien`, `__appeler_lecture`, `__appeler_memoire`), qui
la porte (`LDIS R15,#k` avant `PUSH R1 ; RET`) : la carte et le juge la lisent là.

**Supposons** (Lugus, 0.6s) : essayer des candidats l'un après l'autre et garder le meilleur.

```
supposons x parmi [3, 8, 5, 12] {
    si x > 10 { ecarter; }         // ce candidat ne survit pas (écarter s'écrit aussi avec l'accent)
    noter x;                       // sa note : un entier, comparé signé ; la plus grande gagne
} retenir r;                       // facultatif : r, un logique, dit comment le choix s'est fait
```

Chaque candidat est calculé une fois, avant les lectures ; à chaque lecture, `x` vaut le candidat. Après, `x` garde le
retenu et `r` dit comment : **faux** aucun survivant (`x` = le premier candidat), **vrai** un seul survivant ou une
meilleure note unique, **inconnu** plusieurs survivants sans note (`x` = le premier survivant), **variable** des ex
aequo (`x` = le premier des meilleurs). Ce que la lecture écrit en mémoire est **défait** après elle (elle est jouée dans
une hypothèse, seulement si elle écrit : une fonction `touche rien` peut supposer) ; ce qu'elle affiche reste. Comme pour
l'hypothèse, les variables locales et les écritures des fonctions appelées ne sont pas défaites. `retour`, `arrêter` et
`continuer` ne sortent pas d'une lecture (on écarte) ; `exige CONDITION;` dans une lecture écarte le candidat qui ne la tient pas (0.6t) ; `} retenir r alors { … } sinon { … }` : le bloc `alors` se joue une fois, pour le retenu, si le verdict est vrai (ses écritures restent), `sinon` dans les trois autres cas (0.6u) ; `ecarter;` dans une boucle de la lecture écarte le candidat mais ne
sort que de cette boucle. Au plus 64 candidats ; pas dans une boucle en segments. `supposons`, `parmi`, `ecarter`,
`noter` et `retenir` ne sont pas des mots réservés : ils ne comptent qu'à leur place. Voir `docs/vtx-reactions.md`,
section 54, et `exemples128/supposons.vtx`.

## 6. Déclarations

**Les bornes et les textes (0.69b, Lugus).** Sur Lugus, `t[i]` d'un tableau dynamique (une variable, ou `t[i][j]`) vérifie
son indice : hors du tableau, en lecture comme en écriture, la machine s'arrête et dit la ligne, l'indice et la longueur
(`ligne 4 : t[7] est hors du tableau (sa longueur : 3, les indices vont de 0 à 2)`), plutôt que de lire ou d'écrire à
côté. Le prélude ne se vérifie pas (son code est sûr). Depuis la 0.70, la machine vérifie elle-même
(les instructions LDT et STT) : une case vérifiée coûte une instruction, moins que l'ancienne lecture sans
vérification ; il n'y a donc plus rien à retirer. Vérifié aussi : `s.champ[i]`, et sur Dunon. Un nombre sûr (un
nombre écrit, un calcul, une variable qui ne reçoit que des nombres) ne va pas là où l'on a écrit `texte` (un `soit`, un
paramètre) : `soit m: texte = n;` est refusé ; `texte(n)` écrit un nombre en texte.

```
importer "bibliotheque/cube.vtx";          // inséré une seule fois
importer "bibliotheque/codon.vtx" empreinte "3ca0e81674a433bf";   // 0.61 : ce module-là, et pas un autre
importer empreinte "3ca0e81674a433bf";     // 0.62 : le module de cette empreinte, cherché dans les catalogues
constante N = 16;  constante PI = 3.1415927;  constante GRAND = 5000000000L;
donnees @1[0] = { 1, 2, #FF0000FF, adn"ACGT", 0.5 };
structure Point { x; y; }
tableau pts[8] de Point @PARTAGE[100];     // indice constant vérifié à la compilation
tableau v[16] @2[0];
tableau adn[65536] de quits @1[0];        // 16 quits par mot (4 096 mots) ; adn[i] lit ou écrit un quit
tableau mots_adn[4096] @1[0];             // le même endroit vu mot par mot : 16 bases d'un coup
tableau etats[1000] de logique @2[0];     // 16 logiques par mot
fonction moyenne(a: flottant, b: flottant): flottant { retour (a + b) / 2.0; }
fonction principal() { … }                 // point d'entrée, sans paramètre
```

**Tableaux de quits et de logiques.** `de quits` range 16 valeurs de 0 à 3 par mot, `de logique` 16 logiques par mot : 16 fois moins de mémoire. (Sur Lugus : **64 par mot**, son mot entier de 128 bits ; Dunon : 32. Les boucles réécrites y traitent 64 éléments d'un coup, et des boucles voisines de mêmes bornes, qui se réécrivent chacune, sont **fondues en une seule passe**.) `t[i]` lit ou écrit un seul élément (le compilateur calcule le mot `i / 16` et la place `i mod 16`) ; c'est commode, mais plus lent qu'un tableau ordinaire. Pour traiter 16 éléments d'un coup, on déclare un second tableau ordinaire au même endroit et on travaille mot par mot (`qegal`, `nb_bits`, `fusion`…). **Réécriture automatique, 16 éléments d'un coup.** Une boucle écrite élément par élément,
```
pour i dans 0..4096 { etat[i] = fusion(capteur_a[i], capteur_b[i]); }
```
est réécrite par le compilateur pour traiter un mot entier, donc 16 éléments, à chaque tour, quand trois conditions sont réunies : la boucle avance de 1 en 1 et ne contient que des écritures `T[i] = …` dans des tableaux rangés de même sorte ; chaque valeur ne lit que des éléments d'indice `i` exactement, et des constantes ; elle n'utilise que des opérations quit par quit (`et4`, `ou4`, `non4`, `anti`, `fusion`, `consensus` pour les logiques ; `min4`, `max4`, `addm4`, `cmp3`, `qegal`, `&`, `|`, `^` pour les quits). Les boucles qui comptent (`si a[i] == b[i] { n = n + 1; }`, ou `!=`) et qui somment des quits (`n = n + t[i]`) sont réécrites aussi, avec `qegal` et `nb_bits`, si la valeur de chaque élément tient dans son quit (pas de `cmp3` ni de `qegal` dans une somme ou une comparaison, constantes de 0 à 3). Les éléments du début et de la fin qui ne remplissent pas un mot restent traités un par un. Sinon, la boucle est gardée telle quelle : le résultat est toujours le même. Gain mesuré : environ ×15 sur un tableau ordinaire. Pour compter : ×10,6.

**Les promesses `touche` (Lugus, 0.6r).** Après la parenthèse de l'en-tête (et le type du résultat), une fonction ou une
réaction peut promettre ce qu'elle touche au plus, elle et ses appels : `touche rien` (ni la mémoire ni le monde),
`touche lecture` (lit la mémoire), `touche memoire` (la mémoire, pas le monde), `touche monde` (le dire).

```
fonction somme(n) touche rien { … }
fonction remplir(t, n) touche memoire { … }
reaction moyenne(a, b) -> m touche rien { … }
```

La carte du programme (le lecteur d'ADN en vtx) juge la promesse sur ce que les mots touchent vraiment ; une promesse
rompue arrête la compilation et le rangement, avec le chemin qui la rompt (« par parler → afficher »). Une fonction qui
promet n'est pas recopiée en ligne. À ne pas confondre avec `touche()`, la fonction du clavier : la promesse ne peut
venir qu'après la parenthèse d'un en-tête. Voir `docs/vtx-carnet.md` (section 1 bis) et `docs/vtx-reactions.md`, section 53.

L'indice d'un tableau rangé ne doit pas appeler de fonction ; un tableau rangé ne peut pas être cumulé, et des segments qui y écrivent sont joués l'un après l'autre (deux éléments voisins partagent un mot).

**Les modules promis par leur empreinte (0.61, Lugus et Dunon).** `importer "x.vtx" empreinte "…";` (16 chiffres
hexadécimaux) : le compilateur calcule l'empreinte du texte du module (FNV-1a de 64 bits sur ses caractères, les retours
chariot sautés : un fichier en `\r\n` et le même en `\n` ont la même) et le refuse s'il a changé : « importer : le module
n'est plus celui promis (empreinte attendue …, trouvée …) ». `lugus empreinte FICHIER` (ou `vtx64 empreinte`) la donne. Un
module peut promettre ses propres modules : la chaîne est vérifiée de bout en bout, comme les sommes de contrôle d'un
gestionnaire de paquets. La promesse ne change aucun mot du programme ; sans elle, `importer` reste ce qu'il était.
**Les modules trouvés par leur seule empreinte (0.62, Lugus et Dunon ; le cube, 0.62c).** `importer empreinte "…";`,
sans chemin : le compilateur **choisit le cube du catalogue** (`cube128-1-392.cub`) du dossier qui importe, puis celui
de `bibliotheque/` (dans ce dossier, ou à côté de lui), chacun une fois, et **lit le module à l'adresse** que donne son
empreinte (`docs/vtx-reactions.md`, section 67).
Trouvé, c'est comme `importer "chemin" empreinte "…";` : son texte est vérifié (retouché depuis son catalogue : refusé),
les mêmes mots que par son chemin. Introuvable : « importer : aucun catalogue ne connaît l'empreinte « … » » ; deux
modules différents de cette empreinte (deux copies) : « importer : deux modules portent l'empreinte … : « a » et « b » ».
Le catalogue d'un dossier s'écrit par **`lugus cataloguer DOSSIER`** (le lecteur d'ADN en vtx ; la référence :
`python3 chimie/adn.py cataloguer DOSSIER`) : d'abord son cube (`cube128-1-392.cub`, avec son anti-cube et son ombre : les
modules rangés par leur empreinte, l'index des vibrations), puis sa lecture hex, `catalogue.vtxcat` : une ligne
`module|nom|empreinte|molécules|place`, puis une ligne `molecule|nom|masse|atomes|vibration|place` par fonction compilée. La
vibration est celle de la carte (`lugus carte` dit d'où vient chaque molécule : `docs/vtx-reactions.md`, section 66) ;
`lugus morceaux PROG.vtx` montre les morceaux d'un programme et leur vibration. Pas encore : garder les empreintes des
modules dans l'ADN du programme.

Les données sont rangées après le code et copiées une seule fois au démarrage. Les champs de structure et les cases de tableau sont des entiers (un mot).

## 6 ter. Texte, tas, références et canaux (vtx 0.5)

Ajouts pour que vtx puisse s'écrire lui-même (voir `vtx-0-5-autonomie.md`).

```
soit t = "Bonjour, Vercintorix !";        // texte : longueur, puis un caractère par mot
soit c = 'é';                             // caractère : son numéro Unicode (233)
structure Noeud { valeur, gauche: Noeud, droite: Noeud }   // champs typés : un champ peut désigner une structure
soit n = Noeud { valeur: 7 };              // bloc neuf pris sur le tas ; les champs non nommés valent nul
soit a = Noeud { valeur: 1, gauche: Noeud { valeur: 2 } };
n.valeur = 8;
fonction profondeur(n: Noeud) { si n == nul { retour 0; } … }
ecrire_texte(1, "fini\n");                // canal 1 : la console en texte
soit f = ouvrir_lecture("prog.vtx");      // canaux 2 et suivants : fichiers
tantque fin_de(f) == 0 { soit x = lire_car(f); … }
fermer(f);
```

- **Texte** : un littéral `"…"` est rangé après le code (longueur, puis un caractère par mot). Échappements `\n`, `\t`, `\\`, `\'`, `\"`, `\0`. Sa valeur est une adresse globale, comme toute référence : `(étage << 62) | (fréquence << 24) | place`.
- **Références** : une variable, un paramètre, un retour ou un champ déclaré avec un nom de structure contient l'adresse d'un bloc. `x.champ` lit et écrit le champ (`a.b.c = 1` marche aussi). On ne peut que comparer deux références de même structure (`==`, `!=`) ou une référence à `nul`.
- **Tas** : dans l'étage 3, les cubes 64 à 127 (0.952 ; avant : de 8 388 608 à 14 680 048). `Structure { champ: valeur, … }`, `nouveau(n)` (n mots), `nouveau_de(Structure)` (comme `Structure {}`), `tas_marque()`, `tas_retour(m)` (rend d'un coup tout ce qui a été pris depuis la marque). Pas de libération mot à mot. `nouveau` rend `nul` quand le tas est plein.
- **Le type `texte`** : `soit t: texte = "abc";`, `fonction nom(): texte`, `structure P { nom: texte }`. Une variable initialisée par un texte est un texte (`soit t = "abc";`). Pour la machine, un texte reste une adresse (un mot).
  - `a + b` colle deux textes en un texte neuf, pris sur le tas. Si l'un des deux n'est pas un texte, il est d'abord écrit en texte : `"n = " + n` (entier signé), `"x = " + 1.5`, `"g = " + 5L`, `"l = " + fusion(vrai, faux)` (`variable`).
  - `a == b` et `a != b` comparent le contenu de deux textes (`texte_egal`). Un texte comparé à autre chose qu'un texte (`t == nul`) compare les adresses.
  - `texte(x)` : un entier (signé), un flottant, un long ou un logique écrit en texte. `nombre(t)` : un texte de chiffres (avec un `-` éventuel) vers un entier. `sous_texte(t, debut, fin)` (fin exclue), `position(t, motif)` (la première position, ou −1).
  - Limite : un texte rangé dans un champ est reconnu si le champ est déclaré `texte` dans toutes les structures qui ont un champ de ce nom ; une case de tableau ou une case mémoire (`@3[a]`) n'est jamais un texte (passez par une variable déclarée texte).
- **Fonctions de texte** (prélude) : `longueur(t)`, `car(t, i)`, `changer_car(t, i, c)`, `texte_egal(a, b)`, `texte_neuf(n)`, `ecrire_texte(canal, t)`, `ecrire_nombre(canal, n)`, et `texte`, `nombre`, `sous_texte`, `position`.
- **Canaux** : `lire_car(canal)` et `ecrire_car(canal, x)` ; canal 0 = `entrée()` et `sortie()`, canal 1 = console en texte, 2 et suivants = fichiers ouverts par `ouvrir_lecture(nom)` ou `ouvrir_ecriture(nom)` (le canal, ou −1 en cas d'échec), `fermer(canal)`, `fin_de(canal)` (1 quand tout est lu). Les fichiers sont ceux du dossier courant de la machine Rust ou Python ; les machines du navigateur n'y ont pas accès. Lire un canal vide rend −1.

## 6 bis. Logique à quatre valeurs

Le type `logique` range une valeur de la logique de Belnap dans un quit : deux bits de preuve, *v* (une preuve que c'est vrai) et *f* (une preuve que c'est faux).

| Valeur | v | f | Code | Sens |
|---|---|---|---|---|
| `inconnu` | 0 | 0 | 0 | aucune preuve : en dehors du spectre vrai / faux |
| `faux` | 0 | 1 | 1 | |
| `vrai` | 1 | 0 | 2 | |
| `variable` | 1 | 1 | 3 | des preuves dans les deux sens : les témoignages se contredisent (le bruit) |

```
soit porte: logique = fusion(capteur_a, capteur_b);
selon porte {
    vrai { ouvrir(); }
    faux, inconnu { attendre(); }     // plusieurs valeurs par branche
    autre { alerter(); }              // les valeurs non nommées ; une branche absente ne fait rien
}
```

**Plusieurs lectures d'un coup (0.6l).** `selon` lit de 2 à 4 logiques à la fois, avec ou sans ordre :

```
selon (vue, ouie, flair) {                       // la place compte
    (vrai, vrai, _) { parer(); }                 // _ : n'importe quelle valeur
    (vrai|faux, faux|vrai, vrai) { parer(); }    // | : l'une ou l'autre
    (_, _, faux), (inconnu, inconnu, _) { attendre(); }   // plusieurs motifs pour une branche
    autre { se_garder(); }
}
selon {a, b, c} {                                // sans ordre : trois témoins de même rang
    {vrai, vrai, _} { agir(); }                  // au moins deux oui, n'importe où
    {vrai, faux, inconnu} { demander(); }        // ces trois valeurs, dans n'importe quel ordre
}
```

La première branche qui convient est jouée ; sans `autre`, rien n'est joué si aucune ne convient. Sans ordre, chaque place
nomme une seule valeur (ou `_`) : la branche convient si les valeurs nommées se trouvent parmi les lectures (`_` prend
le reste). Le compilateur **refuse une branche que les précédentes rendent inatteignable** (« cette branche de « selon »
n'est jamais atteinte »), et une branche qui n'a pas autant de places que de lectures. `selon (x)` (une seule valeur
entre parenthèses) garde son sens ordinaire. Lugus et Dunon ; les mêmes mots par les deux compilateurs de chacun.

**La valeur sue (0.848).** `selon` sur un entier lit la réponse d'un service en quatre valeurs : `-1` inconnu (rien
n'a répondu : absent, illisible, la fin de l'entrée), `-2` faux (la réponse est non : pas un cube, pas un dossier),
`-3` variable (des réponses qui se contredisent ; réservé aux services qui le sauront dire), toute autre valeur vrai,
et dans la branche `vrai` la variable est la réponse elle-même :

```
soit c = ouvrir_lecture(nom);
selon c {
    vrai { soit premier = lire_car(c); fermer(c); }      // c est le canal
    inconnu { afficher("pas de fichier « " + nom + " »"); }
    faux, variable { afficher("refusé"); }
}
```

Sur Lugus (128 bits) et en `dunon;` (64), sur Dunon, et forgé ; un `selon` sur un logique garde ses mots
(`tests/test_valeur_sue.py`).

| Opération | Définition | Effet |
|---|---|---|
| `et4(a, b)` | v = v₁ ET v₂, f = f₁ OU f₂ | conjonction |
| `ou4(a, b)` | v = v₁ OU v₂, f = f₁ ET f₂ | disjonction |
| `non4(a)` | échange v et f | vrai ↔ faux ; inconnu et variable restent |
| `anti(a)` | v = NON f, f = NON v | inconnu ↔ variable ; vrai et faux restent (l'antimatière) |
| `fusion(a, b)` | v = v₁ OU v₂, f = f₁ OU f₂ | rassembler deux témoignages : vrai et faux donnent variable |
| `consensus(a, b)` | v = v₁ ET v₂, f = f₁ ET f₂ | ne garder que ce sur quoi les deux s'accordent |
| `logique(x)` | | entier → logique : 0 donne faux, le reste vrai |
| `comme_logique(x)` | | le code 0 à 3 lu comme un logique |
| `entier(p)` | | le code du logique (0 à 3) |

**16 logiques par mot.** Les opérations sont de simples ET et OU sur les deux bits de chaque quit : appliquées à des entiers, elles traitent d'un coup les 16 logiques rangés dans le mot (un par quit, le quit 0 en bas). Une seule instruction `OR` fusionne 16 paires de témoignages.

**Règles.** Un logique ne sert pas de condition : `si p` est refusé, il faut `selon` ou une comparaison (`p == vrai`). Pas d'arithmétique, ni de `&&`, `||`, `!`, `~` sur un logique, ni de mélange avec un entier sans conversion. `vrai` et `faux` gardent leur ancien sens d'entiers 1 et 0 (`tantque vrai`), et deviennent des logiques là où un logique est attendu (variable ou paramètre `logique`, comparaison avec un logique, argument d'une opération logique). `et`, `ou`, `non` restent les alias de `&&`, `||`, `!` ; d'où les noms `et4`, `ou4`, `non4`.

**La frontière avec le binaire.** Belnap reste le cœur de Vercintorix (inconnu 0, faux 1, vrai 2, variable 3 : le bit fort dit « une preuve du vrai », le bit faible « une preuve du faux », et une mémoire vide est inconnue). Pour parler aux systèmes binaires (fichiers, autres langages, l'ombre du cube en 2D), deux fonctions traduisent vers un code d'échange et retour : `binaire(l)` rend 0 (non), 1 (oui), 2 (inconnu) ou 3 (variable), le bit fort disant « pas binaire » ; `quaternaire(b)` rend le logique. Sur 16 logiques rangés dans un mot : `binaire16(x)` et `quaternaire16(x)`, une poignée d'instructions pour les 16 à la fois. Un quit jamais écrit (inconnu) devient 2 : la traduction ne transforme jamais un « je ne sais pas » en « non ».

## 7. Fonctions intégrées

| Fonction | Effet | Instruction du SPU |
|---|---|---|
| `sortie(x)` | écrit x (un long écrit deux mots : bas puis haut) | OUT |
| `bruit()` | des bits imprévisibles de la machine hôte | SYS 5 |
| `entrée()` | lit un mot | IN |
| `gdot(a, b)` | somme des produits des quatre voies | GDOT |
| `qegal(a, b)` | 1 dans le bit bas de chaque quit égal (16 comparaisons d'un coup) | QEGAL |
| `nb_bits(x)` | nombre de bits à 1 | COMPTE |
| `gemv(n, w, q, k, o)` | n produits de w mots d'un coup, étage 2 | GEMV |
| `min4`, `max4`, `addm4` | par quit : minimum, maximum, somme modulo 4 | MIN, MAX, ADDM4 |
| `cmp3(x)` | complément à 3 de chaque quit | CMP3 |
| `x.q(i)` | le quit i d'un mot | EXQ |
| `t[i]`, `t[i] = v` (tableau de quits ou de logiques) | lit ou écrit un quit rangé, sans toucher aux 15 autres | LDQ, STQ |
| `et4`, `ou4`, `non4`, `anti` | logique de Belnap sur un logique ou sur 16 logiques d'un mot | ET4, OU4, NON4, ANTI |
| `fusion`, `consensus` | union et accord des preuves (16 à la fois) | OR, AND |
| `<<q`, `>>q` | décalage d'un nombre de quits | SHL, SHR |
| `binaire(l)`, `quaternaire(b)`, `binaire16`, `quaternaire16` | frontière avec le binaire (code d'échange 0 non, 1 oui, 2 inconnu, 3 variable) | prélude |
| `racine(x)` | racine carrée : flottant, `flottant_64`, `flottant_petuar` | FSQRT, DSQRT, prélude |
| `flottant_petuar` : `+ - * /`, comparaisons, `etat(x)` | flottant quaternaire de 128 bits (quatre points du cube) | prélude (sur ADC, SBC…) |
| `accorder(étage, f)`, `frequence(étage)` | l'étage regarde le cube de fréquence f | SYS 8, SYS 9 |
| `ranger_cube(étage, f)` | écrit le cube sur disque (`cube-ÉTAGE-FRÉQUENCE.cub`) | SYS 11 |
| `presenter()` | montre l'image de l'étage 1 (une fenêtre, Ogmios, PNG ou GIF) | SYS 12 |
| `presenter_cube(f)` | 0.849 : montre l'image rangée dans le cube de fréquence f de l'étage 2 (le point i : 0xRRGGBB, à la taille d'`ecran`), la pose à l'étage 1 et rend son empreinte (FNV-1a de 64 bits des points) ; forgé, une image que la carte vient de rendre (fréquence 200 et plus) se montre depuis la carte sans redescendre (`VTX_PRESENTER_CARTE=0` l'éteint ; l'étage 1 n'est alors pas écrit) | SYS 34 |
| `souris()`, `souris_x(m)`, `souris_y(m)`, `souris_boutons(m)`, `souris_dedans(m)` | la souris dans l'image (0 sans fenêtre) | SYS 16, prélude |
| `touche()`, `appuyee(t)`, `touche_gauche()`… | la prochaine touche (sans attendre), une touche enfoncée | SYS 17, SYS 21 |
| `molette()`, `horloge()`, `cadence(ms)` | crans de molette, millisecondes, cadence des images | SYS 20, 18, 19 |
| `instructions()` | Lugus : le nombre d'instructions jouées depuis le lancement (mesurer un morceau : la différence de deux lectures ; le même traduit ou non, plus grand en pas à pas) | SYS 25 |

**Les tableaux dynamiques de logiques, `logique[]` (0.6, Lugus ; 0.6h : Dunon aussi, comme les bords du monde).** Un tableau qui grandit et dont chaque case porte
une des quatre valeurs (0 inconnu : personne n'a parlé ; 1 faux, 2 vrai : une réponse ; 3 variable : deux réponses
contraires). Il se déclare (`soit t: logique[] = [vrai, inconnu];`), ou se reconnaît à ses valeurs écrites
(`[faux, variable]`) ; il se passe à une fonction (`fonction f(t: logique[])`) et en revient (`: logique[]`) ; `t[i]`
et `pour x dans t` rendent des logiques (pour `selon`, `fusion`, `== vrai`) ; `ajouter`, `inserer`, `retirer`,
`enlever`, `indice`, `contient`, `copie`, `longueur` comme pour les autres tableaux. À côté : `tableau t[n] de logique
@2[a];` reste le tableau rangé, de taille fixe, 64 par mot, pour les grands volumes (il ne se passe pas à une fonction).

**Les quatre valeurs aux bords du monde (0.6, Lugus).** Ce qui vient du dehors dit s'il est su : rien n'a été dit,
`inconnu` ; un oui, `vrai` ; un non, `faux` ; les deux à la fois, `variable`. Une réponse vide ou incomprise n'est jamais
changée en « non ».

| fonction | rend |
|---|---|
| `de_preuves(des_oui, des_non)` | la valeur que font deux comptes de preuves (0 et 0 : inconnu ; les deux : variable) |
| `vers_logique(t: texte)` | une réponse écrite : oui, o, vrai, 1… ; non, n, faux, 0… ; les deux, oui et non… ; le reste : inconnu |
| `lire_logique()` | une ligne du clavier comprise ainsi ; la fin de l'entrée : inconnu |
| `nombre_su(t: texte)` | vrai : un nombre entier ; faux : autre chose ; inconnu : rien d'écrit |
| `fichier_present(nom: texte)` | vrai : le fichier se lit ; faux : il ne se lit pas |
| `dossier_present(nom: texte)` | 0.62 : vrai : un dossier qui se lit ; faux : le nom existe, mais ce n'est pas un dossier ; inconnu : il est absent (ou pas de dossier où chercher) | SYS 28 |
| `cube_mere(nom: texte)` | 0.63 : le cube mère du programme, nommé comme un fichier (`cube128-NOM.cub`, sans fréquence) : ensuite `ranger_cube` écrit le sous-cube `cube128-NOM-ÉTAGE-FRÉQUENCE.cub` et met à jour le cube mère (à l'adresse de chaque fréquence, sur chacun de ses quatre étages, le descripteur de cet étage du sous-cube, 64 bits : 0.64b), et les pages se relisent sous ce nom. Rend l'indicatif (l'empreinte du nom) ; `""` : plus de cube mère ; un nom refusé : faux | SYS 30 |
| `face(f, k)` | 0.64 : une face de la molécule `f` (une fonction passée en valeur), lue dans le cube du programme pendant qu'il tourne : `k` = 0 ce qu'elle est (le genre sur 4 bits : 1 la tête, 2 une fonction, 3 une réaction, 4 empruntée ; ses mots sur 24 bits ; ses lignes de début et de fin, 18 bits chacune), 1 ce qu'elle touche (deux quits : elle-même, avec ses appels), 2 ses racines (sa profondeur, 65535 si jamais atteinte ; combien l'appellent ; la place + 1 de la première), 3 ses branches (combien elle en appelle ; la première et la dernière, leur place + 1), 4 ses promesses (exige, garantit, les exemples, 16 bits chacun ; l'isotope lourd), 5 sa mémoire (l'empreinte de son texte). Le programme lancé depuis son cube (`lugus cube128-PROG.cub`) ; sinon 0 | SYS 31 |
| `centre(f): logique` | 0.64 : le centre de la molécule `f`, à cette lecture : vrai (son code qui tourne est celui du cube), faux (le cube a été réparé en le lisant), variable (son code n'est plus celui du cube), inconnu (pas de faces : lancé depuis son texte, ou sur Dunon) | SYS 31 |
| `__service(29, chemin)` | 0.62c : choisir un cube par son chemin (`cube128-ÉTAGE-FRÉQUENCE.cub`, réparé par son anti-cube et son ombre) : il est accordé dans son étage à la première fréquence libre depuis la sienne, rendue ; ses points se lisent à `cube_adresse(étage, fréquence, place)`. Sur Dunon, le même cube en deux moitiés : la basse à la fréquence rendue, la haute à la suivante. Pas un nom de cube : faux (tout à un moins un) ; absent : inconnu (tout à un) | SYS 29 |
| `lister_dossier(nom: texte)` | 0.62 : les noms du dossier, triés, un texte chacun (un sous-dossier finit par « / ») ; absent ou pas un dossier : vide. Le nom part du dossier du programme ; `""` : ce dossier lui-même | SYS 28 |
| `temoins(t)` | un tableau de réponses (0 rien, 1 non, 2 oui, 3 les deux) rassemblées en une valeur |
| `etat_disque()` | l'état des cubes relus (miroir inversé) : vrai, faux (réparé), variable, inconnu | SYS 22 |
| `anti_couleur(c)`, `pixel_anti(x, y)`, `rectangle_anti(x, y, l, h)` | l'anti-cube des couleurs (255 − c, involutif) | prélude |
| `texte_image(x, y, t, c)`, `texte_image_grand(x, y, t, c, e)`, `largeur_texte(t, e)` | du texte dans l'image (police 5 × 7, accents français) | prélude |
| `souris_glisse()`, `glisse_x(g)`, `glisse_y(g)` | le déplacement de la souris depuis le dernier appel (pixels de l'écran, signé) | SYS 23 |
| conversions | voir la section 3 | ITOF, ITOFS, FTOI, FROUND, ITOD, DTOI… |

## 8. Prélude

Inclus seulement s'il est utilisé : `abs inf sup min max signe poids gdotn copier melange exp2`, ainsi que les fonctions internes des opérateurs signés et des longs. `abs`, `min` et `max` acceptent aussi des flottants et des longs. `exp2(x)` calcule 2^x en flottant (erreur relative au plus 7,4 × 10⁻⁷ de −126 à 127,5 ; 130 instructions).

### Afficher

`sortie(x)` écrit le mot de la machine tel quel, sur le canal 0 : un entier **sans signe** (sur Lugus, −2 s'écrit 340282366920938463463374607431768211454) et un flottant par ses bits. C'est le canal des tests et des autres programmes. Pour lire un résultat, `afficher(x)` l'écrit en clair sur la console, suivi d'un retour à la ligne, selon son type :

| `afficher(x)` avec x | écrit |
|---|---|
| entier | en complément à deux : `afficher(3 - 5)` → `-2` |
| flottant | 7 chiffres significatifs au plus : `3.5`, `0.333333`, `-2.5`, `3.0`, `1.0e20`, `1.23e-5`, `inf`, `nan` |
| long | `-1234567890123` |
| logique | `vrai`, `faux`, `inconnu`, `variable` |
| texte | le texte : `afficher("Bonjour")`, `afficher(nom)` |

`afficher(a, b, c)` écrit plusieurs valeurs sur une ligne, séparées par une espace : `afficher("total :", n, 1.5);`. `ecrire(x)` écrit une valeur sans retour à la ligne, selon son type comme `afficher`.

Sans retour à la ligne, sur un canal choisi : `ecrire_entier(c, n)` (signé), `ecrire_nombre(c, n)` (sans signe), `ecrire_flottant(c, x, d)` (d décimales, au plus 9), `ecrire_long(c, x)`, `ecrire_logique(c, l)`, `ecrire_hexa(c, n)` (`#FF6020C0`), `ecrire_texte(c, t)`, `ecrire_car(c, k)`. Le canal 1 est la console.

Rappel : `7 / 2` entre entiers vaut 3 (division entière) ; `7.0 / 2` vaut 3.5 (un entier mêlé à un flottant devient flottant).

### Mathématiques (flottants)

`pi()`, `racine(x)`, `plancher(x)`, `plafond(x)`, `sinus(x)`, `cosinus(x)`, `tangente(x)` (en radians), `exponentielle(x)`, `logarithme(x)` (népérien), `puissance(x, y)`, `exp2(x)`, `arctangente(x)`, `arctangente2(y, x)` (l'angle du point (x, y), de −π à π), `arcsinus(x)`, `arccosinus(x)`, et `abs`, `min`, `max`. Erreur mesurée contre la bibliothèque de Python : au plus 6 × 10⁻⁸ en relatif pour l'exponentielle et le logarithme, 2,5 × 10⁻⁷ pour les fonctions trigonométriques (en absolu), 5 × 10⁻⁷ pour la puissance (`maths/test_maths.py`). Pour les angles de plus de 10⁸ radians, `sinus` et `cosinus` rendent `nan`.

### Le vocabulaire des nombres (0.6za, Lugus ; 0.61, Dunon aussi)

Un seul mot pour tous les types de nombres (`entier`, `entier_128`, `flottant_64` et le
flottant de 128 bits) : le compilateur choisit la variante par le type des arguments (le plus large : flottant de 128
bits, puis 64, puis `entier_128`, puis entier). Les questions rendent un `logique` ; sur un flottant
**inconnu** (une case jamais écrite) ou **variable** (une contradiction, comme 0/0), elles rendent cet état : le doute
ne se comble pas.

| Mot | Rend |
|---|---|
| `signe(x)` | −1, 0 ou 1, du type de x |
| `est_positif(x)`, `est_negatif(x)`, `est_nul(x)` | logique (strict : 0 n'est ni positif ni négatif) |
| `est_entier(x)` | vrai si x n'a pas de partie décimale (toujours vrai pour un entier ; faux pour l'infini) |
| `est_infini(x)` | vrai pour ±∞ |
| `est_su(x)` | vrai si x est un nombre connu (ni inconnu ni variable) ; un entier est toujours su |
| `partie_entiere(x)`, `partie_decimale(x)` | vers zéro : `partie_entiere(-2.75)` = −2.0, `partie_decimale(-2.75)` = −0.75 ; leur somme refait x |
| `entre(x, a, b)` | logique : a ≤ x ≤ b (signé pour les entiers) |
| `ecart(a, b)` | \|a − b\| |
| `borne(x, a, b)` | x ramené dans [a, b] |
| `arrondi(x, n)` | au plus proche à n décimales, le milieu loin de zéro ; n négatif : aux dizaines (−1), centaines (−2)… ; `arrondi(x)` à un argument reste l'ancien (vers l'entier) |

Une fonction du programme qui porte l'un de ces noms garde la main : le vocabulaire ne s'applique qu'aux mots du
prélude. Les nombres décimaux ne s'écrivent pas tous exactement en base 4 : `partie_decimale(12.4567)` rend
0.45669999…, comme le ferait le binaire. `reste(a, b)` (0.61b) : le reste exact, du signe du dividende (le `%` de Rust
sur les flottants, `fmod` en C) ; `reste(x, 0.0)` et `reste(∞, b)` : variable ; `reste(a, ∞)` : a ; sur les entiers, le
reste signé (par zéro : x). Sur Dunon (0.61) : les mêmes mots,
pour ses flottants de 64 bits et ses entiers de 128 et 64 bits (le flottant de 128 bits de Dunon passe par
`flottant(x)`).

### Le vocabulaire étendu (0.61, Lugus et Dunon)

Plus de deux cents mots, tirés de ce que savent Rust (les entiers, les flottants, les textes, les tranches et les
itérateurs), ses extensions officielles (num, itertools, rand), Arduino (`map`, `constrain`, `bitRead`, `lowByte`,
`sq`, `random`, `millis`, `delay`, `String`) et des moteurs que vtx doit pouvoir accueillir (Unreal Engine 5, Blender) :
des noms français, l'équivalent d'origine en note. Ils sont rangés par familles : nombres, flottants, interpolation,
entiers et bits, textes, tableaux, hasard, temps, vecteurs-quaternions-matrices, couleurs, cube, codes ADN, et (Lugus
seul) les tableaux avec une fonction. La table complète, mot par mot : `docs/vtx-vocabulaire.md` (écrite par
`vtxc/vocabulaire.py` à partir du texte même des mots).

```
afficher(remapper(742, 0, 1023, 0, 180), lire_bit(742, 3), racine_entiere(99));      // 130 0 9
soit q = quaternion_axe_angle(vecteur(0.0, 0.0, 1.0), vers_radians(90.0));
soit vu = quaternion_tourner(q, vecteur(1.0, 0.0, 0.0));                           // (0, 1, 0)
afficher(lire_flottant("1,5e3"), lire_flottant(""), lire_flottant("beaucoup"));     // 1500.0 inconnu variable
afficher(moyenne([12, 7, 19]), mediane([5, 1, 3]), combinaisons([1, 2, 3, 4], 2)[5][1]);
afficher(transformer([1, 2, 3], carre)[2], plier([1, 2, 3], plus, 0));            // Lugus : 9 6
```

- **Un mot pour tous les types** : un mot qui a des variantes dans le prélude (`__mot_x`, `_f`, `_s`, `_w`, `_i`) prend
  celle qui convient aux arguments, sinon le mot lui-même ; une fonction du programme qui porte le même nom garde la
  main.
- **Le doute ne se comble pas** : une question sur une valeur inconnue ou variable rend cet état (`presque_egal`,
  `est_fini`…) ; la moyenne d'un tableau vide est inconnue ; un texte qui n'est pas un nombre est variable.
- **Les vecteurs, quaternions et matrices** sont des tableaux de flottants (`v[0]`…) : un quaternion est (w, x, y, z),
  comme Blender ; une matrice, 16 cases ligne par ligne.
- **Ce qui n'y est pas** : les broches d'Arduino (Lugus et Dunon n'en ont pas), les bibliothèques entières (le
  vocabulaire prépare leur branchement, il ne les recopie pas). `multiplier_ajouter` est exact, en un seul arrondi,
  depuis la 0.65 ; Dunon a les fonctions passées en valeur depuis la 0.65, et les mots du vocabulaire qui prennent
  une fonction. `premier`, `dernier`, `moyenne`… lisent des tableaux d'entiers.

### Hasard

`hasard(n)` : un entier de 0 à n − 1 ; `hasard_entre(a, b)` : de a à b compris ; `hasard_flottant()` : de 0 (compris) à 1 (exclu) ; `hasard_mot()` : 64 bits. Générateur xorshift de 64 bits (13, 7, 17), son état est en `@3[14680057]`. Le hasard de la machine est **reproductible** : sans `graine(n)`, chaque lancement tire la même suite, sur toutes les machines (c'est ce qui permet de tester et de comparer). Pour changer la suite : `graine(entrée())`, ou toute autre valeur.

`bruit()` est l'autre source : des bits **imprévisibles**, pris à la machine hôte (aléa du système et horloge ; service SYS 5). `graine_bruit()` fait `graine(bruit())` : une suite différente à chaque lancement. `bruit_logique()` tire un logique (`inconnu`, `faux`, `vrai` ou `variable`). Un programme qui utilise `bruit` ne donne plus le même résultat d'un lancement à l'autre : pour le vérifier, gardez une graine fixe. Sur la machine quaternaire, cette source serait la lecture d'un quit instable, un état `variable` du signal.

### Tableaux dynamiques

Un tableau dynamique vit dans le tas (étage 3) et grandit seul. Il contient des mots : entiers, textes (un texte est un mot qui le désigne), autres tableaux, ou flottants (voir plus bas).

```
soit t = [5, 3, 9, 1];          // littéral
soit vide = tableau(0);         // n cases à 0
tableau carres[10];             // dans une fonction : comme soit carres = tableau(10)
t[0] = 100;  afficher(t[2]);    // lecture et écriture (pas de contrôle d'indice)
pour x dans t { ecrire(x); }    // parcours, x prend chaque valeur
pour mot: texte dans cles(d) {} // annotation si le compilateur ne voit pas que ce sont des textes
```

| Mot | Effet |
|---|---|
| `longueur(t)` | nombre d'éléments (marche aussi pour un texte) |
| `ajouter(t, v)` / `retirer(t)` | à la fin / enlève et rend le dernier |
| `inserer(t, i, v)` / `enlever(t, i)` | au rang i / enlève et rend l'élément i |
| `vider(t)`, `copie(t)`, `inverser(t)` | |
| `indice(t, v)` | premier rang de v, −1 s'il n'y est pas |
| `contient(t, v)`, `somme(t)` | 1 ou 0 ; somme des éléments |
| `trier(t)` | ordre croissant, entiers signés |

**Tableaux de flottants.** Un littéral qui contient un flottant écrit (`[2.5, -1.0, 4]`) est un tableau de flottants ; les entiers écrits y deviennent des flottants. On peut aussi le déclarer : `soit t: flottant[] = tableau(0);`, et en paramètre ou en retour : `fonction moyenne(t: flottant[]): flottant`. Alors `t[i]` est un flottant, `t[i] = x`, `ajouter`, `inserer`, `indice`, `contient` rangent des flottants, `retirer` et `enlever` en rendent, `somme` additionne en flottants et `trier` trie par valeur (négatifs compris). `pour x dans t` donne des flottants ; `pour x: flottant dans t` l'impose quand le compilateur ne voit pas d'où vient le tableau. Un tableau mélangé (entiers et flottants à la fois) n'existe pas : chaque case est lue selon le type du tableau.

`contient`, `existe`, `commence_par`, `finit_par` rendent 1 ou 0, comme une comparaison, pour servir directement dans `si`. Un logique à quatre valeurs ne sert pas de condition : ces mots ne répondent jamais « inconnu ».

### Le vocabulaire de 0.5zr

Sur les trois machines, dans le prélude (inclus seulement s'il est appelé ; une fonction du programme du même nom
l'emporte) :

| Mot | Effet |
|---|---|
| `maximum(t)`, `minimum(t)` | le plus grand, le plus petit élément (entiers signés ; 0 pour un tableau vide) |
| `combien(t, v)` | combien de fois v est dans t |
| `tranche(t, a, b)` | un tableau neuf : les cases de a à b (b exclu) |
| `sans_doublons(t)` | un tableau neuf, chaque valeur une fois (la première gardée) |
| `brasser(t)` | mélange t sur place (Fisher et Yates : chaque ordre a la même chance) |
| `piocher(t)` | un élément au hasard |
| `tirage(k, a, b)` | k nombres différents de a à b, rangés : `tirage(5, 1, 49)` |
| `inverser_texte(t)`, `combien_texte(t, motif)` | le texte à l'envers ; les apparitions du motif (sans chevauchement) |
| `aligner_droite(t, n)`, `aligner_gauche(t, n)`, `centrer(t, n)` | le texte complété d'espaces jusqu'à n caractères |
| `est_chiffre(c)`, `est_lettre(c)` | 1 ou 0 pour un caractère (les lettres accentuées, œ et Œ comptent) |
| `factorielle(n)`, `parmi(k, n)` | n! ; « k parmi n », les façons de choisir k objets parmi n : `parmi(5, 49)` vaut 1 906 884 |
| `est_premier(n)`, `ppcm(a, b)`, `puissance_entiere(a, b)` | 1 ou 0 ; le plus petit multiple commun ; a^b en entiers |

`exemples/premiers/vocabulaire.vtx` les montre tous ; `tests/test_vocabulaire.py` vérifie les mêmes mots par les
deux compilateurs de chaque machine.

### Dictionnaires

`soit d = dico();` puis `ranger(d, cle, valeur)`, `trouver(d, cle)` (0 si la clé manque), `existe(d, cle)` (la clé a une entrée), `cles(d)` (un tableau de textes, dans l'ordre de la table de hachage, pas dans l'ordre d'arrivée). Les clés sont des textes, la valeur est un mot.

### Savoir à quatre valeurs

Un dictionnaire sait aussi *ce qu'il sait* de chaque clé, en logique à quatre valeurs (la logique de Belnap, faite pour une base qui reçoit des informations contradictoires) :

| | `savoir(d, cle)` | obtenu par |
|---|---|---|
| `vrai` | affirmé | `affirmer(d, cle, v)`, ou `ranger` |
| `faux` | nié | `nier(d, cle)` ; ou clé absente d'un dico **fermé** (`dico()`) |
| `inconnu` | jamais dit | clé absente d'un dico **ouvert** (`dico_ouvert()`), ou pas de dico (0) |
| `variable` | contredit | affirmé avec deux valeurs différentes, ou affirmé puis nié (ou l'inverse) |

`ranger` met à jour une valeur (un compteur, par exemple) : c'est une variable du programme, pas une affirmation, il ne crée jamais de contradiction. `affirmer` est un témoignage : un second témoignage différent rend la clé `variable` au lieu d'écraser le premier ; `trouver` rend la dernière valeur. Un dico fermé suppose qu'il sait tout (ce qui n'y est pas est faux) ; un dico ouvert sait qu'il ne sait pas tout.

**Changer le sens des mots.** Les quatre états gardent la même structure dans tous les domaines (inconnu : trop peu d'information ; variable : trop d'information), mais pas le même nom. `nommer(l, noms)` rend le nom choisi par le domaine, dans l'ordre inconnu, faux, vrai, variable :

```
soit recherche = ["hors de portée", "réfuté", "confirmé", "ambigu"];
afficher(nommer(savoir(d, "cube"), recherche));
```

### Mots sur les textes

`majuscules(t)`, `minuscules(t)`, `nettoyer(t)` (espaces au début et à la fin), `repeter(t, n)`, `remplacer(t, ancien, nouveau)`, `decouper(t, separateur)` (un tableau de textes), `assembler(tableau, separateur)`, `commence_par(t, debut)`, `finit_par(t, fin)`, `car_texte(c)` (un texte d'un caractère), et déjà `sous_texte`, `position`, `nombre`, `texte`. Divers : `pgcd(a, b)`, `borne(x, min, max)`.

### Lire au clavier

`lire_ligne()` attend une ligne tapée au clavier et la rend comme texte, sans le retour à la ligne ; `nombre(lire_ligne()) sinon 0` pour un entier. Ce qui a été écrit avant (la question) est affiché d'abord. Dans `ogmios.exe`, la ligne se tape dans la fenêtre d'exécution. À la fin de l'entrée (fichier ou flux fermé), `lire_ligne()` rend un texte vide.

### La mémoire qui se libère, la mémoire qui dure

Chaque bloc du tas (`nouveau`, structures, tableaux, textes, dicos) porte un mot d'en-tête avec sa taille, juste avant lui.

- `liberer(h)` rend un bloc ; `nouveau` reprend d'abord un bloc libéré de la bonne taille (une liste par taille jusqu'à 64 mots, une liste pour les grands). Un tableau qui grandit et un dico qui grandit rendent eux-mêmes leurs anciens blocs.
- `ramasser()` : le ramasse-miettes. Il part de ce que tiennent les variables (la pile, de `pile()` au sommet) et des poignées protégées par `proteger(h)` (une poignée rangée seulement dans `@1` ou `@2` doit être protégée), suit toutes les liaisons, et libère les blocs qu'on ne peut plus atteindre ; il rend le nombre de mots libérés. Il est prudent : un nombre qui ressemble à une poignée garde son bloc. Appelez-le comme une instruction (`ramasser();` ou `soit n = ramasser();`).
- **Purge automatique** (0.952) : le tas a une limite, qui part de 5,7 millions de mots. Arrivé là, `nouveau` ramasse les miettes ; la limite passe ensuite au double de ce qui vit encore, jusqu'à un milliard de mots (section 41). Le balayage fond les blocs libres voisins, et une suite libre au sommet fait redescendre le tas.
- `tas_utilise()` : les mots pris par le tas. `tas_marque()` et `tas_retour(m)` restent (tas_retour vide aussi les listes de blocs libres).
- `sauver_tas(nom, racine)` enregistre tout le tas dans le fichier `nom` (et son en-tête dans `nom.ent`) ; `charger_tas(nom)` le recharge et rend la racine (0 si le fichier n'existe pas). La racine est une poignée : pour une structure, `sauver_tas("m", entier(s))`, puis au lancement suivant `soit s: Souvenir = charger_tas("m");` (une déclaration explicite vaut conversion d'un entier en référence).
- `sauver_bloc(nom, adresse, n)` et `charger_bloc(nom, adresse, n)` : n mots à partir d'une adresse globale, dans un fichier binaire.
- Exemples : `exemples/premiers/ramasser.vtx`, `exemples/premiers/memoire.vtx`. Nouvelles fonctions intégrées : `pile()` (le sommet de la pile) et `__service(code, argument)` (un service de la machine hôte).

### Les cubes nommés (0.845, Lugus et Dunon)

Un programme dit quels cubes il emploie ; le compilateur leur choisit une fréquence, ou prend celle qui est écrite.

```
cube relief @2;                       // fréquence choisie : de 199 en descendant (l'ADN, le monde)
cube passage @2 arn;                  // un cube de l'ARN : de 255 en descendant (200 et plus vivent sur la carte)
cube tuiles[4] @2 frequence 17;       // une famille de quatre cubes, fréquences 17 à 20
cube lumiere @2 frequence 203;        // sa fréquence, écrite

@relief[i] = h;                       // le point i du cube : @2[(199 << 24) + (i)]
soit t0 = @tuiles(t)[k];              // le point k du cube t de la famille : @2[((17 + (t)) << 24) + (k)]
```

- **C'est une écriture**, comme les appels en série : les deux compilateurs réécrivent les jetons dès la lecture ; le
  programme produit les mêmes mots que s'il avait écrit les adresses à la main (`tests/test_cubes_nommes.py`).
- **Refusé, et dit de même par les deux compilateurs** : deux cubes du même nom ; deux cubes qui se recouvrent (les
  fréquences écrites, puis les choisies) ; un étage autre que 1, 2 ou 3 (l'étage 0 porte le code) ; une famille lue sans
  son numéro (`@f[i]`), un cube seul lu comme une famille (`@a(t)[i]`) ; plus de fréquence libre.
- **Ce que le compilateur ne voit pas** : une adresse écrite à la main (`@2[(199 << 24) + i]`) peut encore tomber sur un
  cube nommé. Dans un programme neuf, nommez tous vos cubes ; les fréquences choisies descendent de 199 pour ne pas
  croiser les petites fréquences des anciens programmes.
- Les fréquences en dessous de 256 sont celles que la carte directe (Gutuater) et Taranis rangent d'un seul tenant :
  un cube nommé y gagne leur vitesse.
- **La liaison (0.847, la forge)** : un cube lu ou écrit par son nom (`@nom[i]`, `@nom(t)[i]`, ou à la main sous la
  forme `@2[(F << 24) + i]`) garde séparées sa fréquence et sa place jusque dans le programme forgé : la machine prend
  la page `(F << 8) | (i >> 16)` sans faire puis défaire l'adresse entière. Le mot lu est le même (hors de la carte
  directe, l'adresse est refaite). Une adresse rangée d'abord dans une variable (`soit base = (F << 24); @2[base + i]`)
  ne se lie pas : nommez le cube (le Druide le propose).
- Exemple : `exemples128/cubes_nommes.vtx`.

### Additionner les cubes : les fréquences

Chaque étage 1, 2 et 3 regarde un cube de 256³ mots choisi par sa **fréquence** (0 au départ). `accorder(étage, f)` fait regarder à l'étage le cube de fréquence f et rend l'ancienne fréquence : le contenu du cube quitté est gardé, celui du cube retrouvé revient intact. `frequence(étage)` dit quel cube est regardé. L'étage 0 (le code et la pile) ne change pas de cube (`accorder(0, …)` rend 4294967295). Il y a autant de cubes que de fréquences : la mémoire s'additionne cube par cube sans changer la taille des mots. Les pointeurs d'un cube (poignées du tas, par exemple) ne valent que dans ce cube. Exemple : `exemples/premiers/cubes.vtx`.

**Cubes sur disque.** `ranger_cube(étage, f)` écrit le cube de fréquence f dans le fichier `cube-ÉTAGE-FRÉQUENCE.cub`, à côté du programme (par exemple `cube-1-262.cub`) et rend le nombre de pages écrites. Si l'étage regarde ce cube, le fichier en est une copie et le cube reste en place ; si le cube est rangé, il quitte la mémoire. `accorder(étage, f)` retrouve un cube : en mémoire s'il y est encore, sinon dans son fichier (d'un lancement à l'autre aussi : le fichier reste). Le nom du fichier porte la fréquence : Ogmios et `vtx cubes DOSSIER` les listent avec le nom de la note quand la fréquence en est une (262 → do4, 330 → mi4, 392 → sol4). Dans Ogmios, `cubes` dit ce que regarde chaque étage et ce qui est en mémoire ou sur disque ; `cube ÉTAGE FRÉQUENCE` fait regarder ce cube à l'étage et l'affiche. Format : `VTXCUB01`, puis pour chaque page non nulle son numéro (u32) et ses 65 536 mots (u32, petit boutiste) ; les pages jamais écrites ne prennent pas de place. Exemple : `exemples/premiers/cubes_disque.vtx`.
Contraintes : un cube a au plus 2^24 mots (64 Mo) ; la page de 256 Ko est l'unité d'écriture et de lecture ; accorder un étage déplace ses 256 pages (lecture de tout le fichier si le cube vient du disque) : à réserver aux changements de cube, pas à l'intérieur d'une boucle serrée ; un pointeur ne vaut que dans son cube, donc il faut accorder avant de le suivre ; un cube rangé n'est pas lu par le programme tant qu'il n'est pas accordé ; aucun contrôle de version entre deux lancements (un programme qui change de format de données doit changer de fréquence) ; l'étage 0 ne change pas de cube. Variable d'environnement `VTX_CUBES_PAGES=N` : au-delà de N pages rangées en mémoire, le cube quitté va au disque tout seul. Services 11 (ranger) et 8 (accorder) : machines Rust et Python ; les machines JavaScript n'ont pas de disque.

**Le miroir inversé** (0.5). Chaque cube rangé s'écrit avec son **anti-cube** : `anticube-1-262.cub` à côté de `cube-1-262.cub` (au SPU-64 : `anticube64-…`, en-tête `VTXANS01`, `VTXANS64`). C'est l'opposé complet, celui de la figure du cube et de l'anti-cube vu par son centre gris : les valeurs sont complémentées (comme 255 − c pour une couleur) **et les places aussi** (le mot `#RRGGBB` est rangé à `#(FF-RR)(FF-GG)(FF-BB)`). Ainsi la même place des deux fichiers porte deux mots différents du cube (aucun point n'est son propre opposé) : une panne qui frappe les deux fichiers au même endroit (le même bit inversé, la même page remise à zéro) devient deux erreurs distinctes, que l'ombre rectifie. C'est un RAID 1 dont la seconde copie est l'opposée de la première : une panne qui frappe les deux copies de la même façon (une page remise à zéro, un fichier tronqué, une écriture folle) les laisserait d'accord dans l'erreur, alors que l'accord d'une copie et de son opposée, « tout à 1 », ne survit pas à ces pannes. Bit par bit, la paire (copie, anti-copie) est un quit de Belnap : (1, 0) et (0, 1) les deux valeurs sûres, (0, 0) l'absence, (1, 1) la contradiction. À la relecture, `etat_disque()` rend le pire état vu depuis son dernier appel : `vrai` (les deux copies s'accordent), `faux` (une seule était lisible, effacée, abîmée ou tronquée : le cube est rendu à partir d'elle **et la copie manquante est refaite**), `variable` (elles se contredisent : la première est gardée, et le programme le sait), `inconnu` (rien n'a été relu). **L'ombre, la troisième voix.** Avec deux copies, une contradiction se voit mais ne se tranche pas. Un troisième fichier, l'ombre (`ombre-1-262.cub`, `VTXOMB01`), tranche. Chaque page (un RR) a ses colonnes de liaison : pour chaque GG, la colonne des 256 mots BB = 00 à FF. L'ombre d'une colonne est faite de neuf mots, en binaire (ou exclusif) : o0, le ou exclusif des 256 mots ; o1 à o8, celui des mots dont la coordonnée hex BB a son bit k à 1. La formule intègre le hex : un mot abîmé à BB change o0 de son erreur, et chaque ok de cette erreur ou de rien selon les bits de BB ; relire l'ombre redonne donc l'erreur et l'adresse, et le mot est rectifié par un seul ou exclusif. Colonne par colonne, la relecture garde la copie qui s'accorde avec l'ombre, sinon celle que l'ombre rectifie ; `etat_disque()` dit alors `faux` (réparé), et les trois fichiers sont réécrits. Ce qui reste `variable` : une colonne abîmée de plus d'un mot dans les deux copies, ou une contradiction sans ombre ; rien n'est alors réécrit, pour garder la preuve. Limites honnêtes : un cube d'une seule page dont cette page est détruite dans les deux fichiers ne se reconstruit pas (l'ombre rectifie un mot par colonne, pas une colonne entière) ; l'ombre ne couvre pas les brins du SPU-64 (le miroir seul les garde). Coût : l'ombre fait 3,5 % du cube. C'est un code de la famille de Hamming (les bits de l'adresse disent où est l'erreur), rangé selon la géométrie du cube. Vérifié sur les quatre machines, treize avaries (`tests/test_miroir.py`).

La machine Rust ne prend la mémoire que là où l'on écrit (pages de 65 536 mots ; l'étage 0 d'un bloc de 64 Mo) : un petit programme prend quelques Mo, pas 256.

### Parler

`parler(t)` dit le texte `t` à voix haute : la machine Rust ouvre le canal spécial `voix:` et, à sa fermeture, le fait lire par la synthèse vocale de Windows (une voix française si elle est installée) ; ailleurs par `espeak-ng` ou `espeak` s'ils sont là, sinon rien. L'appel attend la fin de la phrase. La machine Python n'a pas de voix (sans accès aux fichiers, `parler` ne fait rien).

### Dessiner

**Gobatix, premier pas.** `presenter()` montre l'image préparée par `ecran` : la machine la copie vers une sortie et rend 0 tant que tout va bien, 1 quand la fenêtre a été fermée, 4294967295 si le programme n'a pas d'image (service 12). `vtx toile prog.vtx` ouvre une fenêtre Win32 (60 images par seconde au plus, `cadence(ms)` la change ; l'image est agrandie sans déformation ; la souris et le clavier y vont au programme) ; `vtx toile prog.vtx --images DOSSIER [--max N] [--pas K]` écrit `image-0001.png`… sans fenêtre (toutes les machines). Exemples : `exemples/toile/cube_tournant.vtx`, un cube en fil de fer qui tourne (flottants 32 bits, projection en perspective) ; `exemples/toile/cube_chromatique.vtx`, **le cube chromatique lui-même** : ses huit sommets sont les couleurs `#000000`… `#FFFFFF`, chaque face montre le fondu réel de ses couleurs, un quadrillage coupe chaque axe aux quits du poids fort (`0x40`, `0x80`, `0xC0`), et la diagonale des gris porte ses cinq points.

`ecran(l, h)` prépare une image de l × h points, rangée ligne par ligne dans l'étage 1 (sa taille en `@3[14680058]` et `@3[14680059]`) : chaque pixel est un point `#RRGGBBAA` du cube. `pixel(x, y, c)`, `trait(x0, y0, x1, y1, c)`, `rectangle(x, y, l, h, c)`, `disque(cx, cy, r, c)`, `triangle(x0, y0, c0, x1, y1, c1, x2, y2, c2)` (plein, la couleur fondue d'un sommet à l'autre : ombrage de Gouraud) y dessinent (ce qui sort de l'image est ignoré) ; `rgb(r, g, b)` donne la couleur `#RRGGBBFF`. Après l'exécution, Ogmios montre l'image (F6 : image, cube en perspective, à plat) ; `vtx dessin prog.vtx image.png [échelle]` l'écrit en PNG. Exemple : `exemples/premiers/dessin.vtx`.

**Gobatix interactif : souris, clavier, animation.** Mêmes fonctions sur le SPU-32 et le SPU-64 ; sans fenêtre (tests, fichiers), la souris, les touches et la molette valent 0.

- `presenter()` montre une **image finie** : le programme dessine déjà la suivante dans l'étage 1 sans que l'écran le voie (le double tampon), ce qui supprime le scintillement. `cadence(ms)` règle l'intervalle minimal entre deux images (16 ms par défaut, 60 images par seconde ; 0 : sans attendre) et rend l'ancienne ; c'est aussi la durée de chaque image d'un GIF. `horloge()` : les millisecondes depuis le lancement.
- `souris()` rend un mot : x (bits 0 à 11), y (12 à 23), en points de l'image ; boutons (24 à 26 : gauche 1, droit 2, milieu 4) ; « dans l'image » (27). `souris_x(m)`, `souris_y(m)`, `souris_boutons(m)`, `souris_dedans(m)` les lisent. `molette()` : les crans depuis le dernier appel (vers l'avant : positif ; comparer avec `.>`).
- `touche()` rend la prochaine touche appuyée **sans attendre** (0 s'il n'y en a pas) : un caractère (`97` pour « a », `13` Entrée, `27` Échap, `32` espace), ou 65536 + le code d'une touche sans caractère : `touche_gauche()`, `touche_haut()`, `touche_droite()`, `touche_bas()` (et F1 à F12, début, fin, pages, insertion, suppression). `appuyee(t)` rend 1 tant que la touche est enfoncée (pour un jeu : `si appuyee(touche_gauche()) == 1 { … }` ; Maj, Ctrl et Alt : `appuyee(65552)`, `appuyee(65553)`, `appuyee(65554)`). `lire_ligne()` reste la lecture d'une ligne entière dans le terminal.
- **L'anti-cube des couleurs.** `anti_couleur(c)` = 255 − c sur chaque voie (65 535 − c en points profonds), l'alpha gardé : la symétrie du cube par son centre gris, celle qui échange le triangle rouge-vert-bleu et le triangle cyan-magenta-jaune. Comme `anti(anti(c)) = c`, `pixel_anti(x, y)` et `rectangle_anti(x, y, l, h)` posent un curseur, une sélection ou un objet qui bouge **sans garder le fond** : on le pose avant `presenter()`, on le repose après, et l'image revient intacte (`exemples/toile/peindre.vtx`).
- Exemples : `exemples/toile/peindre.vtx` (peindre à la souris, palette, molette, un carré qui rebondit, poussé aux flèches) ; `exemples/toile/cube_tournant.vtx` (le cube suit la souris, molette : plus ou moins près, espace : pause).
- **Enregistrer.** Dans Ogmios, **Ctrl+G** (ou le bouton « Enregistrer (GIF) ») commence et finit l'enregistrement : chaque image présentée s'ajoute, et `programme-1.gif` s'écrit à côté du programme. Hors d'Ogmios : `vtx toile prog.vtx --gif anim.gif [--max N] [--pas K]`. Le GIF garde la palette du cube (6 niveaux par voie, 216 couleurs, et 39 gris ; une trame ordonnée garde exactes les couleurs de la grille 0, 51, 102… 255) ; chaque image n'écrit que ce qui a changé : un point inchangé n'apporte aucune preuve nouvelle, il est *inconnu* et devient transparent ; une image identique allonge la précédente.
- **Du texte dans l'image.** `texte_image(x, y, "Points de vie : 100", rgb(255, 220, 120))` écrit dans l'image, le coin haut gauche en (x, y), avec une police de 5 × 7 points (6 points par caractère, 9 par ligne ; `\n` revient à la ligne) ; `texte_image_grand(x, y, t, c, e)` agrandit chaque point e fois ; les deux rendent la largeur écrite, et `largeur_texte(t, e)` la donne d'avance (pour centrer). La police couvre l'ASCII, les lettres françaises (é è ê ë à â ç ù û ô î ï É È À Ç) et × · « » ° ; un autre caractère laisse sa place vide. Elle est rangée dans le prélude en hex : chaque glyphe, cinq colonnes de deux chiffres.
- **Tourner la tête à la souris.** `souris_glisse()` rend le déplacement de la souris depuis le dernier appel, en pixels de l'écran, même au-delà des bords de l'image tant qu'un bouton est tenu ; `glisse_x(g)` et `glisse_y(g)` le lisent, signés (`si glisse_x(g) .> 0 { … }`). Pour un jeu : appeler une fois par image et tourner d'autant.
- **Rejouer des gestes.** `--scenario FICHIER` rejoue souris, touches et molette image par image (une ligne « IMAGE souris X Y BOUTONS », « IMAGE touche CODE », « IMAGE appui CODE », « IMAGE relache CODE », « IMAGE molette CRANS », « IMAGE glisse DX DY ») : pour montrer ou vérifier un programme interactif sans écran (`exemples/toile/peindre.scenario`, `tests/test_toile.py`).

### Correction d'erreur diamant (`importer "bibliotheque/diamant.vtx";`)

Un mot de 16 quits lu sur un canal bruité peut avoir un quit décalé d'un niveau. Les lectures à un pas d'un mot valide forment un losange, le diamant ; le code n'utilise que des mots dont les diamants ne se touchent pas.

- **Détecter** : `damier_proteger(d)` (30 bits de données, un quit de parité), `damier_etat(m)` : `vrai` si intact, `variable` si une erreur est vue ; `damier_donnee(m)`.
- **Corriger** : `diamant_proteger(d)` (26 bits de données, 3 quits de contrôle : la somme des quits pondérés par leur rang vaut 0 modulo 33), `diamant_etat(m)` : `vrai` intact, `faux` lecture fausse corrigée, `variable` erreur vue mais impossible à corriger, `inconnu` mot nul (jamais écrit) ; `diamant_corriger(m)`, `diamant_donnee(m)`.
- Mesuré (`bibliotheque/test_diamant.py`) : toute erreur d'un niveau est corrigée ; avec 1 % d'erreurs par quit, 12 % des mots seraient faux sans code, 0,8 % restent faux avec le diamant (0,3 % sont signalés `variable`). Deux erreurs dans un même mot sont souvent mal corrigées : c'est la limite d'un code à un seul diamant.

## 9. Mémoire et registres

- Quatre étages (0 à 3) ; **l'étage d'une adresse est un quit** (`adr >> 62`) : 0 le code et la pile, 1 les cubes, 2 le
  travail, 3 le tas, les souvenirs et la provenance. Une adresse globale : `(étage << 62) | (fréquence << 24) | place` ;
  `@2[a]` lit l'étage 2 (la fréquence et la place dans `a`). L'étage 0 contient le code : y écrire peut écraser le
  programme.
- **Les régions** (0.859l) : `region NOM @E[A..B];` au niveau du programme réserve les adresses A à B - 1 de l'étage E ;
  `@NOM[i]` lit et écrit son mot i. Refusées : deux régions qui se recouvrent, une région sur une réserve (ci-dessous),
  et dans tout programme une écriture à une adresse écrite dans une réserve. Voir docs/vtx-carte-des-roles.md.
- Réservés dans l'étage 3 : le tas (de 8 388 608 à 14 680 048), son pointeur (14 680 056), l'état du hasard (14 680 057),
  la taille de l'image (14 680 058 et 59), les copies des tableaux cumulés (depuis 0.859l : 16 777 216 à 17 825 792, le cube 1 de l'étage 3), le journal des
  hypothèses (à partir de 15 728 640).
- Registres : R1 à R8 de travail (R1 le résultat), R9 à R12 les variables les plus employées, R13 le cadre, R14 la pile ;
  chaque registre a 128 bits.

## 10. Outils

| Commande | Effet |
|---|---|
| `python3 vtx.py run prog.vtx [entrées]` | compiler et exécuter |
| `vtx installer` / `vtx desinstaller` | associe les fichiers `.vtx` à Ogmios, avec l'icône du cube (Windows : registre de l'utilisateur ; Linux : type MIME et lanceur) |
| `vtx icone fichier.ico\|.png [taille]` | écrit l'icône du cube chromatique |
| `vtx arbre prog.vtx [entrées]` | exécute, puis écrit l'arbre des liaisons de la mémoire (objets du tas, dicos et leurs états, hypothèses) |
| `vtx dessin prog.vtx image.png [échelle]` | exécute, puis écrit l'image dessinée par le programme |
| `vtx toile prog.vtx [--images DOSSIER \| --gif FICHIER] [--max N] [--pas K] [--scenario FICHIER]` | exécute un programme qui appelle `presenter()` : fenêtre (Windows), images PNG ou animation GIF ; `vtx toile64` : la même chose sur le SPU-64 |
| `vtx cubes [DOSSIER]` | liste les cubes rangés sur disque (`cube-ÉTAGE-FRÉQUENCE.cub`) avec le nom de la note |
| `python3 vtx.py profil prog.vtx [entrées]` | histogramme des instructions et des accès par étage |
| `python3 vtx.py compile prog.vtx` / `asm prog.vtx` | assembleur, ou code machine en hexadécimal |
| `python3 vtx.py trace prog.vtx [entrées] [--de N] [--max N] [--arret ADR] [--regs]` | une ligne par instruction, registres, point d'arrêt |
| `python3 vtx.py deboguer prog.vtx [entrées]` | débogueur interactif au niveau du source (voir section 10 bis) |
| `python3 vtx.py partition prog.vtx [entrées]` | partition automatique des tâches : accords, mesures, notes, temps gagné (section 10 ter) |
| `python3 vtx.py test` | suite de tests du langage |

Machines : `vtx.py` (référence), `Vtx.java`, `jeu3/vm_rapide.js` (interprète), `jeu3/vm_traduite.js` (traduction du code machine en fonctions JavaScript, environ 3,5 fois plus rapide). Le corpus `corpus_conformite.txt` et ses résultats `corpus_attendu.txt` servent à valider toute nouvelle machine.

## 10 bis. Débogueur

`python3 vtx.py deboguer prog.vtx [entrées]` démarre le programme et s'arrête à sa première instruction. Les arrêts se font au début des instructions source, dans le programme et dans les fichiers importés ; le prélude est traversé sans arrêt.

| Commande | Effet |
|---|---|
| `p`, `pas` | instruction suivante, en entrant dans les fonctions appelées |
| `s`, `suivant` | instruction suivante de la même fonction, sans entrer dans les appels |
| `f`, `sortir` | termine la fonction en cours ; arrêt à l'instruction suivante de l'appelant |
| `c`, `continuer` | jusqu'au prochain point d'arrêt ou la fin |
| `a 12`, `a outils.vtx:10` | point d'arrêt à une ligne (d'un fichier importé avec `fichier:ligne`) |
| `e 12` | retire un point d'arrêt |
| `v nom`, `vars` | valeur d'une variable, ou de toutes celles de la fonction (entier avec sa lecture signée, flottant, long) |
| `pile` | pile d'appels avec fichier et ligne de chaque appel |
| `mem @2[100] 8` | 8 mots de l'étage 2 à partir de l'adresse 100 |
| `regs`, `où`, `sorties`, `aide`, `q` | registres, emplacement, sorties, aide, fin |

Chaque commande s'arrête après 50 millions d'instructions sans atteindre son arrêt, en indiquant l'endroit atteint. Le débogage ne change pas l'exécution : même nombre d'instructions qu'une exécution normale. Les erreurs de compilation dans un fichier importé indiquent ce fichier et sa ligne (`lib/outil.vtx, ligne 2 : expression attendue`).

Pour Python, la classe `Debogueur(src, entrées, dossier, nom)` offre les mêmes opérations : `demarrer`, `pas`, `suivant`, `sortir`, `continuer`, `arreter_a(ligne, fichier)`, `enlever`, `valeur(nom)`, `variables`, `pile`, `memoire`.

**Dans Ogmios, sur Lugus (0.5zr).** Le pas à pas (F7, F8, Maj+F8 pour sortir de la fonction, F5, F9) montre
d'abord ce que le programme entend : la pile des appels (chaque fonction avec sa ligne), puis les variables de chaque
fonction de la pile, par leur nom et selon leur sorte : `nom = "Lugus"`, `grille = [3, 12, 25, 31, 44]`,
`noms = ["Vercingétorix", "Ogmios"]`, `poids = 2.5`, `l = inconnu`, `message = (pas encore de texte)`. Les registres
et le cadre suivent. vtxc128 écrit pour cela `code.sym` en pas à pas (le nom, la place et la sorte de chaque
variable) ; `vtx-spu regarder128 prog.vtx LIGNE [FOIS] [--sortir]` montre la même vue sans fenêtre. Un entier
dont la valeur désigne un tableau du tas est montré comme le tableau (le texte du programme ne dit pas lequel des deux
il est). Senos et Dunon montrent encore les cases du cadre (-1, -2…).

## 10 ter. Partition automatique des tâches

Rien n'est à écrire dans le programme. Dès qu'une fonction contient au moins deux appels de fonctions écrits l'un après l'autre comme instructions (`a(); b(); c();`), le compilateur en fait un **accord** :

1. Il calcule ce que chaque appel lit et écrit, fonctions appelées comprises : les tableaux (leur zone exacte), les cases à adresse constante, un étage entier pour une adresse calculée, tous les étages pour un étage variable, et les entrées et sorties, dont l'ordre compte.
2. Deux tâches sont en conflit si l'une écrit ce que l'autre lit ou écrit. Il range dans une même **mesure** les tâches sans conflit entre elles ; une tâche va dans la mesure qui suit la dernière tâche avec laquelle elle est en conflit.
3. Chaque fonction reçoit une **note**, sa fréquence signature : la4 (440 Hz) pour la première, puis les touches suivantes du piano. Chaque note a son canal optique sur la grille de 50 GHz à partir de 191,30 THz.
4. Le programme s'exécute mesure après mesure. Les tâches d'une même mesure peuvent être jouées ensemble ; l'émulateur les joue l'une après l'autre et mesure le temps qu'elles auraient pris ensemble.

`python3 vtx.py partition partition/orchestre.vtx` affiche par exemple :

```
accord 0 dans principal (orchestre.vtx, ligne 87) : 6 tâches en 3 mesure(s)
  mesure 1 : la4 preparer_image | la#4 preparer_memoire
  mesure 2 : si4 histogramme | do5 flou | do#5 recherche
  mesure 3 : ré5 contraste
```

**Segments.** `pour i dans a..b en segments { … }` découpe la boucle en 12 morceaux consécutifs (6 cylindres × 2 temps, comme un moteur V6) : 12 se partage aussi bien sur 2, 3, 4 ou 6 cœurs. `en N segments` accepte N de 2 à 18 et l'arrondit au multiple de 6 supérieur (6, 12 ou 18 : 6 cylindres × 1, 2 ou 3 temps), Le nombre de segments est fixé à la compilation ; le nombre de cylindres est celui de la machine qui joue le programme (ses cœurs), et le résultat ne dépend jamais de lui. `vtx.py partition` mesure le temps sur les cœurs de la machine moins un, laissé au système et à l'affichage (`--laisser N` pour en laisser N, `--cylindres N` pour imposer le nombre). Les accords imbriqués (les segments d'une tâche) partagent les mêmes cylindres que l'accord qui les contient. Chaque segment est une tâche. Le compilateur prouve qu'ils sont indépendants quand chaque écriture dans un tableau se fait à la case de l'indice (`t[i]`, `t[i + 3]`) et que rien d'autre n'est écrit que les autres lisent ; ils vont alors dans une même mesure. Sinon, ils sont joués l'un après l'autre, ce qui revient à la boucle ordinaire. Un segment ne peut pas modifier une variable déclarée hors de la boucle, ni sortir de la boucle (`arrêter`, `retour`, `hypothèse` sont refusés) : écrivez plutôt dans un tableau, à la case de l'indice. Les bornes sont évaluées une seule fois. Une fonction appelée dans un segment est prise en entier : si elle écrit un tableau à un indice reçu en paramètre, les segments sont joués l'un après l'autre.

**Tableaux cumulés.** Un histogramme ou une somme écrit à des cases qui ne dépendent pas de l'indice, donc les segments se gêneraient. `en segments cumulant T` (ou `cumulant T, U`) donne à chaque segment sa propre copie de `T`, remise à zéro, puis ajoute toutes les copies dans `T` une fois les segments finis. Le résultat est exactement celui de la boucle ordinaire, car l'addition sur 32 bits ne dépend pas de l'ordre. Pour que ce soit sûr, dans la boucle `T` ne peut s'écrire que sous la forme `T[x] = T[x] + valeur` (ou `valeur + T[x]`, ou `T[x] - valeur`), avec la même case des deux côtés et une valeur qui ne lit pas `T`. Toute autre lecture de `T`, une adresse calculée qui pourrait l'atteindre, ou une fonction appelée qui le touche, est refusée. Les champs de structure sont permis (`ps[k].n = ps[k].n + 1`). Les copies vivent dans `@3[16777216..17825792]` (0x1000000 à 0x1100000, le cube 1 de l'étage 3 ; avant la 0.859l, 0xE00000, qui recouvrait les listes libres du tas), zone réservée : un tableau déclaré là est refusé quand un programme utilise `cumulant`. Sans partition, `cumulant` est sans effet et la boucle est ordinaire.

**En bandes** (0.77). `pour i dans a..b en bandes { … }` donne les mêmes mots qu'`en segments`, avec une promesse de
plus : chaque tour n'écrit que dans sa part du cube, et ne lit rien de ce qu'un autre tour écrit (le rouleau de lumière :
chaque cellule ne touche que sa propre lumière ; une image : chaque colonne n'écrit que ses points). Forgé, chaque cœur
reçoit une bande (des segments qui se suivent) et **écrit directement dans le cube commun**, sans copie ni fusion ;
chacun note les mots qu'il lit et écrit (un bit par mot), et si la promesse n'est pas tenue (un cœur a écrit un mot qu'un
autre lisait ou écrivait), la machine s'arrête et le dit, avec la ligne (« écrivez « en segments » »), comme pour t[i]
hors du tableau. Sur un seul cœur (et sur Lugus), la boucle se joue dans l'ordre et la promesse n'est pas vérifiée.
`en segments` reste le mode sûr pour tout programme (chaque cœur son propre cube, puis la fusion), plus lent quand la
boucle remue beaucoup de mémoire.

**Noms des segments.** Dans la partition, les segments portent les ordinaux gaulois des comptes de fournées de La Graufesenque : *cintux* (1er), *allos* (2e), *tritios*, *petuarios*, *pinpetos*, *suexos* (6e). Avec 6 segments, le nom est celui du cylindre : `histogramme·tritios`. Avec 12 ou 18, c'est cylindre puis temps : `flou·tritios·allos` est le segment du 3e cylindre au 2e temps. Les formes sont celles des inscriptions (*cintux* et *allos* sont sûrs ; plusieurs autres sont reconstruits par les linguistes).

L'analyse est prudente : en cas de doute, elle sépare les tâches. Seuls les appels écrits comme instructions forment des tâches (pas `x = f();`), et les fonctions du prélude ne sont jamais réordonnées. Une tâche ne peut pas modifier les variables locales de l'appelant, ce qui rend le réordonnancement sûr.

## 11. Exemple

```
importer "bibliotheque/cube.vtx";

fonction luminance(c): flottant {
    retour 0.2126 * voie(c, 0) + 0.7152 * voie(c, 1) + 0.0722 * voie(c, 2);
}

fonction principal() {
    soit total: long = 0;
    soit n = entrée();
    pour i dans 0..n {
        soit c = entrée();
        total = total + c;
        sortie(arrondi(luminance(c)));
    }
    sortie(total);
}
```

## 12. Limites connues (0.845)

- **`entier_64`** coupe à 64 bits sur Lugus depuis la 0.859n, dans le code machine x86-64 et la forge de vtxc128 depuis
  la 0.859s ; l'ancienne forge Python (forge128.py, le repli) le refuse encore en le disant. `entier_128_signe` d'un
  entier_64 n'est pas encore dans la forge (le code machine l'a).
- `t[i]` est vérifié pour une variable, `t[i][j]` et `s.champ[i]` ; pas encore pour une poignée calculée (`f()[i]`).
- Un type de fonction ne peut pas contenir un autre type de fonction (`fonction(fonction(entier)): entier`).
- `importer` sans `comme` insère le texte du module, ses noms tels quels : deux modules qui ont une fonction du même nom se
  gênent. `importer "geometrie.vtx" comme geo;` donne à chacun ses noms (section 14).
- Pas de type « une valeur ou son absence » pour tout type : les services rendent des sentinelles (−1, −2) à comparer ;
  seul le flottant porte son état de Belnap.
- Une adresse écrite à la main n'est pas vérifiée contre les cubes nommés.
- Le débogueur n'a pas de points d'arrêt conditionnels ni de surveillance d'une case mémoire ; les noms des variables ne
  sont montrés que sur Lugus.
- Les sections 6 ter et 8 gardent quelques exemples écrits pour le SPU-32 : leur sens vaut sur Lugus, leurs nombres
  (tailles, sentinelles) suivent les sections 3 et 9.

## 13. Le langage est-il complet ? (revue du 1er décembre 2026, 0.859m)

Assez pour de vrais programmes : vtxc128 (le compilateur, 27 000 lignes), le lecteur d'ADN, le Druide, Taranis sont
écrits en vtx, et se forgent en code machine. Ce qui est là : les entiers (32, 128 bits, 64 avec `dunon;`), les
flottants quaternaires (32, 64, 128), le logique de Belnap et `selon`, les textes, les structures aux champs typés, les
tableaux dynamiques (imbriqués), les dictionnaires et le savoir à quatre valeurs, les fonctions en valeur et leurs
types, les modules promis par empreinte, les fichiers, les dossiers, l'entrée, le hasard, les mathématiques de
128 bits, l'hypothèse (annuler, valider), les réactions, les cubes, les régions.

Ce qui manque, du plus utile au moins utile. L'ordre choisi par le créateur (le 1er décembre) : 1, 2, 7, 6, 5, 3, 4,
8. Faits (0.859n) : 1, 2, 7, 6, 5, 3, 4 et 8 (section 14 ; pour le 5, la voie A choisie par le créateur, B plus tard pour
le débogage).

1. **Les arguments du programme en texte.** `entrée()` ne rend que des nombres : un chemin passé au programme s'écrit
   aujourd'hui caractère par caractère (le lecteur d'ADN). Le pilote `vtx` (la ligne de commande) en aura besoin.
2. **Une bibliothèque de base partagée.** `lire_fichier` est réécrit dans trois programmes (le Druide, le conseiller,
   Gutuater) ; manquent aussi `ecrire_fichier`, `joindre` (l'inverse de `decouper`), un texte formaté.
3. **Les fonctions sans nom et les fermetures** (`fonction(a) { retour a + k; }` dans une expression) : refusées ; une
   valeur de fonction ne capture rien (l'adresse d'une molécule nommée).
4. **Un espace de noms par module** : `importer` insère le texte (section 12).
5. **Une valeur ou son absence, et les erreurs** : des sentinelles (−1, −2). Le logique de Belnap pourrait porter
   l'état (inconnu : absent ; variable : contradiction), comme le flottant le fait déjà.
6. **`entier_64` par variable** : un alias du 128 sur Lugus (section 12).
7. **Une fonction pour plusieurs types** : les variantes du prélude (`__…_x`, `_f`, `_s`, `_w`, `_i`) ne sont pas
   ouvertes aux programmes.
8. La date (seulement `horloge`), le réseau, lancer un programme (seulement dans Ogmios) : absents.

## 14. Ajouts de la 0.859n (les huit points de la revue)

**Les arguments du programme en texte.** `nombre_arguments()` : combien de mots suivent le programme sur la ligne de
commande ; `argument(i): texte` : le mot i (le premier : 0 ; un argument qui n'existe pas : le texte vide). `entrée()`
continue d'en lire les nombres. Lugus (`lugus prog.vtx a b`), la forge et le code machine (Linux : argv en UTF-8 ;
Windows : la ligne de commande, un mot entre guillemets est un argument).

```
fonction principal() {
    pour i dans 0..nombre_arguments() {
        afficher(argument(i));
    }
}
```

**La bibliothèque de base** (dans le prélude ; un programme peut garder la sienne, du même nom) :
`lire_fichier(nom): texte` (le fichier entier, les retours chariot retirés ; le texte vide s'il n'est pas là),
`ecrire_fichier(nom, t)` (0, ou -1), `joindre(morceaux, sep): texte` (l'inverse de `decouper`),
`formater(modele, valeurs): texte` (chaque `{}` du modèle reçoit le texte suivant :
`formater("{} + {} = {}", [texte(2), texte(3), "cinq"])`).

**Une fonction pour plusieurs types de nombres.** Plusieurs fonctions du programme peuvent porter le même nom, avec le
même nombre de paramètres, chacune pour un type de nombre. L'appel choisit celle qui convient aux arguments, comme pour
les mots du prélude : le flottant le plus large parmi eux (flottant, flottant_64), sinon l'entier le plus
large (entier_128) ; sinon, ou si cette version n'existe pas, la version de base (celle
dont les paramètres n'ont pas de type de nombre, ou la première écrite). Deux versions pour les mêmes types : refusé.

```
fonction moitie(n) { retour n / 2; }
fonction moitie(r: flottant): flottant { retour r / 2.0; }
// moitie(7) vaut 3, moitie(7.0) vaut 3.5
```

Pas encore : choisir entre textes, logiques ou structures (seulement des nombres), ni un nombre de paramètres différent.

**`entier_64` par variable (le point 6).** Sur Lugus, une variable, un paramètre, un résultat ou un champ de type
`entier_64` (ou `long`) a 64 bits : rangé sans signe, coupé à 64 bits à chaque calcul (`+ - * << /`, `~`), signé pour
`./ .% .>>` et `.< .<= .> .>=` (le bit 63). Un calcul qui mêle un entier_64 et un entier est un entier_64 ; un entier
rangé dans un entier_64 est coupé. `entier_64(x)` convertit (un flottant : tronqué, saturé à 64 bits signés) ;
`entier(x)` rend les 64 bits tels quels ; `entier_128_signe(x)`, `flottant_signe(x)` les lisent signés ; `abs`, `min`,
`max` le comptent signé. Avec `dunon;`, `entier_64` est l'entier (64 bits). Depuis la 0.859s, le code machine x86-64
(`lugus forger --x64-…`, et `vtx forger`) et la forge de vtxc128 (le Rust) le traduisent aussi, avec les mêmes
résultats que Lugus (exemples/essai8/long64.vtx).

```
soit a: entier_64 = 18446744073709551615;
sortie(a + 1);       // 0
sortie(a .< 0);      // 1 : -1 en 64 bits signés
```

**Une valeur ou son absence : les fonctions à état (le point 5, voie A).** Une fonction déclarée `: T?` rend sa valeur
avec un état de Belnap : `retour x;` rend x, *vrai* ; `retour inconnu;` (ou la fin de la fonction sans retour) : rien
n'a été trouvé ; `retour variable;` : une contradiction, une erreur ; `retour faux;` : refusé. L'appel se lit avec
`selon`, la branche `vrai(v)` nomme la valeur (`vrai(_)` : sans la nommer) :

```
fonction chercher(t, v): entier? {
    pour i dans 0..longueur(t) {
        si t[i] == v { retour i; }
    }
    retour inconnu;
}
selon chercher(t, 15) {
    vrai(i) { afficher(i); }
    inconnu { afficher("absent"); }
}
```

L'état est rangé à part (le mot @3[16777210]) ; `selon … vrai(v)` le lit juste après l'appel. Les deux compilateurs le
traduisent en instructions ordinaires : Lugus, la forge et le code machine le font sans rien de plus. Pas encore : le
compilateur n'exige pas que l'état d'une fonction à état soit regardé (un appel lu comme une valeur ordinaire prend la
valeur, 0 si l'état n'est pas vrai).

**Une erreur qui remonte : la voie B (0.859t, pour le débogage).** `echouer(message);` lève une erreur : la fonction
s'arrête, et chaque fonction qui l'a appelée aussi, jusqu'au premier `essayer` qui l'attend ; si aucun ne l'attend,
`principal` écrit l'erreur et sa trace (les fonctions traversées, avec leurs lignes) et le programme s'arrête.

```
fonction diviser(a, b) {
    si b == 0 { echouer("division par zéro"); }
    retour a / b;
}
essayer {
    afficher(diviser(10, 0));
    afficher("pas ici");
} sinon (e) {
    afficher("rattrapé : " + e);       // e : le message (un texte)
    afficher(trace_erreur());          // « dans diviser (ligne 2) », une ligne par fonction traversée
}
```

`sinon (e)` nomme le message ; `sinon { … }` sans nom ; `essayer { … }` seul : l'erreur est oubliée. Dans une fonction
à état (`: T?`), une erreur qui la traverse rend l'état *variable* (une contradiction) : la branche `variable` d'un
`selon` la reçoit, et l'erreur y est rattrapée (comme par un `essayer`). Une erreur est la valeur *variable* de Belnap
qui remonte.

Comment : rien ne change dans un programme qui ne nomme ni `echouer` ni `essayer` (pas un mot). Dans un programme qui
les nomme, chaque appel d'une fonction du programme (ou d'une variable qui tient une fonction) est fait avant le reste
de son instruction, mis dans une variable et vérifié aussitôt (le mot @3[16777209]) ; une instruction qui appelle
encore une fonction (la droite de `&&` et `||`, la condition d'un `tantque`, les bornes d'un `pour`) est vérifiée
juste après. `essayer` est une boucle d'un tour : on n'en sort pas par `arrêter` ou `continuer` (refusé en le disant ;
`retour` oui). Pas dans une hypothèse, un `supposons` ou une boucle en segments. Les deux compilateurs donnent les
mêmes mots ; Lugus, le code machine et la forge les jouent (la forge ne sait pas encore les fonctions sans nom).

**`tracer;` : les erreurs de la machine dans la voie B (0.876).** Écrit au début du programme, `tracer;` met tout le
programme dans la voie B, et les erreurs de la machine y passent : un indice hors d'un tableau dynamique (`t[7] est hors
du tableau (sa longueur : 3)`) et une référence nulle dont on lit ou écrit un champ (`« p » est nul : son champ « x »
ne se lit pas`). Elles remontent comme un `echouer`, se rattrapent par `essayer … sinon (e)`, et `trace_erreur()` dit
les fonctions traversées ; personne ne les rattrape : `principal` écrit l'erreur et sa trace, le code de sortie est 1.
Rien n'est lu ni écrit à côté : l'indice est regardé avant l'accès, la référence avant le champ.

```
tracer;
fonction lire(t, k) { retour t[k]; }
fonction principal() {
    essayer { afficher(lire([1, 2, 3], 7)); } sinon (e) { afficher(e); afficher(trace_erreur()); }
}
```

Sans `tracer;`, rien ne change (les mêmes mots qu'avant) : la machine s'arrête sur un indice fautif et dit la ligne. Le
prix : chaque accès regardé deux fois, et chaque instruction vérifiée ; c'est un outil de débogage. Pas encore : une
référence nulle venue d'autre chose qu'une variable (`a.b.c`), les tableaux fixes (leur indice constant est déjà
refusé à la compilation), et ce qui reste hors de la voie B (une hypothèse, un `supposons`, une boucle en segments). La
division par zéro reste définie (ce n'est pas une erreur). `exemples/premiers/erreurs_machine.vtx`.

**Le pont natif : Vulkan écrit en vtx (0.881).** `importer "taranis/vulkan.vtx";` donne au code machine sous Windows
la carte graphique sans Rust : `vk_ouvrir()` prend une ardoise (de la mémoire hors du cube, remise à zéro), où l'on
écrit les structures de Vulkan avec `poser1`, `poser2`, `poser4`, `poser8` et qu'on relit avec `lire1` … `lire8` ;
`vk_appel(v, VK_…, a0, …, a9)` appelle une des 38 fonctions de Vulkan (vulkan-1.dll, importée en clair dans la table
d'import, seulement par les programmes qui s'en servent). On ne lit et n'écrit que dans une ardoise ou dans une mémoire
rendue par `vkMapMemory` ; ailleurs, rien ne se fait et `natif_refus()` le compte. Les pointeurs donnés à Vulkan, lui,
les suit : le pont ne les garde pas. Sur Lugus, la forge et le code machine Linux, `vk_ouvrir()` rend une machine sans
carte (`v.la == 0`). `taranis/sonde.vtx` : la sonde de Taranis en vtx.

**`taranis;` : les boucles du code machine sur la carte (0.882).** Écrit au début d'un programme avec `dunon;`,
`taranis;` envoie à la carte graphique (code machine sous Windows) chaque boucle `en segments` dont Taranis sait écrire
le noyau, comme la forge le fait déjà ; sinon (pas de carte, une page de l'étage 2 avec des brins, une écriture hors du
monde), la boucle est jouée par le processeur. Les résultats sont les mêmes. `VTX_TARANIS=bavard` dit chaque lancement.
`exemples/premiers/taranis_machine.vtx`.

**La promesse et l'avance (0.884).** Le monde de l'étage 2 reste sur la carte entre les boucles (0.883) ; il ne
redescend que quand le processeur le lit. Une boucle dont toutes les écritures sont à la case du tour (`@2[i] = …`,
`@2[i + d] = …` avec `d` un nombre, une constante, ou une valeur d'avant la boucle que le corps ne change pas) est
*promise* : le compilateur le voit, et avant de la jouer on vérifie que les cases écrites tiennent dans les pages de la
carte. Elle ne peut alors pas échouer : pas de copie de garde, et elle part *en avance*, sans attendre la carte. Son
résultat est de l'ARN (U) jusqu'à ce qu'il soit fixé (T) : quand le processeur touche l'étage 2, avant une boucle qui
n'est pas promise, ou quand une quatrième boucle part (trois au plus en vol). Écrire autrement (`@2[2 * i]`, `@2[t[i]]`)
reste permis : la boucle attend alors la carte, comme en 0.883. `VTX_TARANIS=sage` (ou `bavard-sage`) : sans l'avance,
pour comparer.

**Le prisme (0.885).** Sur la carte, les mots de 64 bits coûtent cher (une GeForce les émule en 32 bits). Or les 32 bits
du bas d'une somme, d'une différence, d'un produit, d'un décalage à gauche ou d'une opération bit à bit ne dépendent que
des 32 bits du bas : `(x * 2654435761 + i) & M` (M une constante de 32 bits) se calcule tout entier dans le *faisceau
bas*, en 32 bits natifs, puis remonte en 64. Le résultat est le même au bit près ; rien n'est vérifié à l'exécution.
`taranis_sans_prisme;` (au lieu de `taranis;`) écrit les noyaux sans le prisme, pour comparer.
`taranis_dire;` (au lieu de `taranis;`, 0.894) : à la forge, le compilateur dit chaque boucle en segments : « sur la
carte » (ses mots, ses valeurs du dehors, sa promesse) ou « au processeur » et pourquoi.

**La redescente progressive (0.886).** Quand le processeur lit une page qui vit sur la carte, seule cette page
redescend ; s'il lit à la suite, la fenêtre double (1, 2, 4 … 64 pages). Le reste du monde reste sur la carte.

**L'écran sur la carte (0.890).** Les boucles `en segments` d'un programme `taranis;` peuvent écrire l'écran
(`@1[i] = point`) sur la carte : l'étage 1 y vit comme l'étage 2, et ne redescend que quand le processeur le lit
(`presenter()` sur le processeur, en attendant la présentation directe).

**La présentation directe (0.891).** Dans un programme `taranis;`, si l'écran vit sur la carte (une boucle `en segments`
l'a peint), `presenter()` le montre par la carte elle-même : une chaîne d'images (MAILBOX si la carte l'a : trois
images, l'écran prend la plus récente ; sinon FIFO), sans repasser par le processeur. Sinon, comme avant.

**Le regard du Druide (0.892).** Les états Belnap des points de l'écran s'écrivent à la fréquence 1 de l'étage 1
(`@1[(1 << 24) + i]` : 0 inconnu, 1 faux, 2 vrai, 3 variable). Avec la présentation directe, `VTX_REGARD=druide` ou la
touche D montrent ces états sur l'image : les points inconnus bleuis, les variables teintés de magenta.

**Les fonctions sans nom, et leur mémoire (le point 3).** `fonction(a, b) { … }` s'écrit dans une expression, à
l'intérieur d'une fonction ; sa valeur s'appelle comme une fonction en valeur, se range, se passe, se rend.

```
fonction compteur(depart, pas) {
    retour fonction() { depart = depart + pas; retour depart; };
}
soit a = compteur(0, 1);
a(); a();
afficher(a());          // 3
```

Les variables de la fonction autour qu'elle nomme (paramètres compris) sont **partagées et vivantes** : elles ne sont
pas copiées, elles vivent dans une boîte d'ARN (un bloc du tas, une par appel de la fonction autour), que la fonction
autour et ses fonctions sans nom lisent et écrivent toutes. La boîte survit à la fonction autour tant qu'une fermeture
la tient (le ramasse-miettes la garde).

- **Trois phases** : *vive*, *fanée*, *morte*. `fonction(x) vit N { … }` : N appels dans chaque phase ;
  `dure D` : D millisecondes dans chaque phase (`horloge`) ; les deux ensemble : la phase la plus avancée. Fanée, la
  fermeture travaille encore, mais sa mémoire vieillit (on le lit avec `phase`). Morte : à l'appel suivant, ses places à
  elle sont effacées (une fois) et l'appel ne fait rien : il rend 0, l'état inconnu.
- **Pas d'effet de bord** : une fermeture qui meurt n'efface que les variables qu'elle est seule à nommer ; une variable
  que la fonction autour lit ou écrit, ou qu'une autre fermeture nomme, reste.
- `phase(f)` : *vrai* (vive, confirmée, ou une fonction nommée), *inconnu* (fanée), *faux* (morte).
- Les places effacées sont rendues : leur brin redevient libre (ni ADN ni ARN ; `est_arn` le dit). Comme une mort
  n'efface que les places de la fermeture seule, plus personne ne les lit : le 0 qui y reste n'est jamais pris pour une
  valeur.
- `raviver(f)` : une fermeture vive ou fanée redevient vive (ses appels et son âge remis à zéro) ; une morte reste morte.
- `confirmer(f)` : la fermeture ne meurt plus, et les places qu'elle nomme deviennent de l'ADN : elles ne s'écrivent
  plus (une écriture arrête la machine, comme pour `fixer`). Les autres places de la boîte restent de l'ARN.

```
soit essais = 0;
soit relire = fonction() vit 2 { essais = essais + 1; retour lire_fichier("donnees.txt"); };
selon phase(relire) { vrai { … } inconnu { … } faux { … } variable { } }
```

Depuis la 0.859u : une fonction sans nom s'écrit dans une fonction sans nom. Chacune a sa boîte pour celles qu'elle
écrit, et la boîte de celle qui l'entoure se range dans la sienne (une chaîne de boîtes) : une fonction sans nom voit
les variables de la fonction qui l'entoure et celles du niveau au-dessus, partagées et vivantes.

```
fonction fabrique(depart) {
    soit total = depart;
    retour fonction(pas) {
        soit compte = 0;
        retour fonction() { compte = compte + 1; total = total + pas; retour total; };
    };
}
```

La variable d'une boucle `pour` se prend aussi, par valeur : chaque fonction sans nom garde la valeur du tour où elle
est née (rangée dans sa fermeture, après ses neuf mots), sans partage et sans effet de bord ; elle ne l'écrit pas
(refusé en le disant).

```
pour i dans 0..4 { ajouter(fs, fonction() { retour i * 10; }); }    // 0, 10, 20, 30
```

Depuis la 0.859v : la variable de boucle de deux niveaux au-dessus se prend aussi (la fonction sans nom du milieu
la prend par valeur, et celle du dedans la prend d'elle) ; `soit f = fonction(): flottant { … };` donne à `f` le type
`fonction(): flottant` (son appel rend un flottant) ; la forge (le Rust) sait les fonctions passées en valeur et les
fonctions sans nom (un aiguillage sur leurs numéros). Pas encore : une variable de plus de deux niveaux au-dessus
(refusée en le disant) ; plus de 64 variables prises dans une même fonction. Les deux
compilateurs donnent les mêmes mots ; Lugus et le code machine les jouent.

Depuis la 0.940 : ce qu'une fonction sans nom prend **garde ce qu'il tient** : un tableau de flottants, de textes, de logiques, de
structures, un tableau de tableaux, un texte, un relatif, une énumération, une structure se lisent et s'écrivent dedans comme autour.
(Avant, sans rien dire, la case d'un tableau de flottants ou de textes y rendait ses bits, et un relatif s'y comparait sans son
signe ; une structure était refusée.) Elle appelle aussi les fonctions que tiennent les variables d'autour :
`fonction compose(f, g) { retour fonction(x) { retour f(g(x)); }; }`. Un nombre dont le type vient d'un appel s'écrit : `soit x: flottant = f();` ; le compilateur le
demande (« une fonction sans nom prend « x » : écrivez son type »). Test : `tests/test_sans_nom.py`.

Une variable qui reçoit une fonction (une fonction sans nom, le nom d'une fonction, ou une variable qui en tient une)
s'appelle elle-même, même si une fonction du prélude ou intégrée porte son nom (`soit bas = fonction() { … }; bas();`).
Pas encore pour un paramètre : un paramètre qui porte le nom d'une fonction du prélude appelle la fonction.

**Les espaces de noms (le point 4).** `importer "geometrie.vtx" comme geo;` : les fonctions, constantes, structures,
tableaux et réactions du module se nomment `geo.aire(…)`, `geo.PI`, `geo.Point { x: 1, y: 2 }`, `p: geo.Point` ;
dans le module, ils gardent leur nom court. Deux modules qui ont chacun une fonction `aire` ne se gênent plus.

- `importer` sans `comme` reste comme avant (le texte du fichier inséré, ses noms tels quels).
- Un module peut en importer un autre avec `comme` (dans geometrie.vtx : `importer "outils.vtx" comme o;`, puis
  `o.double(v)`) ; un fichier importé sous deux noms (`comme g1`, `comme g2`) donne deux copies.
- Les deux compilateurs font la même réécriture des jetons (`geo.aire` devient le nom `geo__aire`).
- Pas encore : Dunon (le SPU-64) ne connaît pas `comme` ; un nom de module ne doit pas être aussi le nom d'une variable
  (`geo.x` serait lu comme le module) ; un module importé *sans* `comme` à l'intérieur d'un module nommé prend le nom de
  celui-ci.
- **Les cubes nommés et les régions d'un module** (0.936) sont les siens : `cube relief @2;` dans `carte.vtx` importé
  `comme ca` est `ca.relief` (`@ca.relief[i]`, `@ca.tuiles(t)[i]`, `@ca.notes[i]`) ; dans le module, `@relief[i]`.
  Ils ne heurtent pas ceux du programme ; deux cubes qui se recouvrent, ou deux régions, sont refusés comme avant, avec le
  nom tel qu'on l'écrit (« cette région recouvre la région « ca.notes » »). Une énumération d'un module se nomme de même
  (`ca.Outil.pinceau`). Test : `tests/test_modules_cubes.py`.

**La date, lancer, le réseau (le point 8).**

- `maintenant()` : les secondes écoulées depuis le 1er janvier 1970 à minuit, en temps universel (UTC).
  `date_annee(s)`, `date_mois(s)`, `date_jour(s)`, `date_heure(s)`, `date_minute(s)`, `date_seconde(s)`,
  `date_jour_semaine(s)` (1 lundi … 7 dimanche), `date_texte(s)` (« 2026-12-05 19:50:00 »). `heure_locale()` (0.942) : la
  même chose à l'heure d'ici ; `decalage_local()` : les secondes qui les séparent (Paris : 3600 en hiver, 7200 en été).
- `environnement(nom)` (0.942) : une variable du système (« PATH », « TZ »…) ; le texte vide si elle n'existe pas.
- `lancer(commande)` : la commande lancée par le système (`sh -c` ; Windows : `cmd /c`), attendue ; rend son code de
  sortie (0 : réussi), -1 si elle n'a pas pu partir. Ce que le programme a déjà écrit sort avant ce qu'écrit la
  commande.
- `connecter("hôte:port")` : une liaison TCP, un canal qui s'écrit (`ecrire_car`, `ecrire_texte`) et se lit
  (`lire_car`, `lire_ligne_de(canal)`, en UTF-8) comme un fichier, et se ferme avec `fermer`. -1 si impossible.
  `lire_ligne_de` lit aussi une ligne d'un fichier ouvert.
- Lugus (Linux et Windows), vtx128.py et le code machine (Linux et Windows) : la date, lancer et le réseau (0.859o :
  le code machine de Linux parle au système directement, socket et DNS compris, le premier « nameserver » de
  /etc/resolv.conf, en UDP ; celui de Windows charge ws2_32.dll au premier `connecter`). IPv4 seulement. Sans dossier de travail (les tests, le corpus), lancer et connecter
  sont refusés comme les fichiers.

**Le pilote `vtx` (0.859o).** (Depuis la 0.939, l'outil est `vtxc/vtx.vtx` et fait bien plus : section 22.) vtxc128 en code
machine se lance comme un outil, sans Rust ni Python :

- `vtx PROG.vtx [ARGUMENTS…]` : PROG forgé en code machine pour ce système (à côté de lui : `PROG` ou `PROG.exe`),
  puis lancé avec ses arguments.
- `vtx forger PROG.vtx [-o EXE]` : l'exécutable seulement.
- `vtx version`.
- `systeme()` : 1 Linux, 2 Windows.

**Le code de sortie (0.859w).** `quitter(code)` arrête le programme aussitôt (ce qu'il a écrit sort d'abord) et rend
`code` au système (0 à 255 ; 0 : réussi). Un programme qui finit sans `quitter` rend 0 ; une erreur que personne ne
rattrape (`echouer` hors d'un `essayer`) rend 1. Lugus, vtx128.py, le code machine (Linux et Windows) et la forge le
rendent ; le pilote `vtx PROG.vtx` rend le code du programme (1 s'il n'a pas pu le forger). Dans un `.bat` :
`if errorlevel 1 …` ; dans un shell : `$?`.

**La fenêtre du code machine (0.859x).** Un programme forgé en code machine pour Windows (`vtx PROG.vtx`, ou
`lugus forger PROG.vtx --x64-windows`) ouvre sa fenêtre à la première image : `ecran(l, h)`, `pixel`, `presenter()`
(qui attend la `cadence`, 16 ms par défaut), `souris()`, `souris_glisse()`, `molette()`, `touche()`, `appuyee(t)`, comme
avec Lugus. La fenêtre est agrandie d'un nombre entier de fois (au plus 8, dans 1280 × 800) ; elle se redimensionne,
l'image suit ; la croix la fait rendre 1 par `presenter()`. Comment : user32 et gdi32 chargées à la première image
(LoadLibraryA), une procédure de fenêtre écrite en assembleur (forge/x64/fichiers.s, io_fenetre), et `presenter()`
écrit en vtx dans le runtime du code machine (les points de 16 bits par canal ramenés à 8, un service par point :
environ 0,6 ms pour 320 × 200). Pas encore : Linux (X11) : `presenter()` y rend 0 et la souris et le clavier ne disent
rien, comme Lugus lu par un tube ; `presenter_cube` ; le titre de la fenêtre (« Vercintorix »).

Depuis la 0.859y : les points de matière (`point`, 128 bits) passent dans le code machine (variables, paramètres,
constantes `#RRGGBB`, `@1[i] = p`) et s'y montrent comme avec Lugus ; `__service(47, 0)` dit l'état de la fenêtre du
code machine (100 ouverte, 0 jamais demandée, sinon l'étape qui a échoué, plus 256 fois l'erreur de Windows).
**Ogmios en vtx** (`ogmios/ogmios.vtx`) se forge en code machine : `vtx forger ogmios/ogmios.vtx -o ogmios_vtx.exe`,
puis `ogmios_vtx FICHIER.vtx [CHEMIN DE vtx.exe]` ; F5 y lance le programme avec ce vtx (sa sortie en bas) ; sur Lugus
(et sur la toile), F5 garde la machine fille.

0.859z : `titre_fenetre(t)` pose le titre de la fenêtre du code machine (ailleurs : rien, rend 0) ; `mul_haut(a, b)`
et `mul_haut_signe(a, b)` passent dans le code machine. Ogmios en vtx porte son premier numéro : Ogmios 0.1.

0.860 : **Ogmios 0.2**, la disposition d'Ogmios (ogmios.exe) écrite en vtx : les boutons en haut (Ouvrir, Enregistrer,
Lancer, Pas à pas, les entrées du programme, l'étage, la vue) ; le texte à gauche ; la paillasse au centre (la réaction
du curseur : ses atomes en cases rangées par vagues, leur élément H, O, N, C par la valence, ses liaisons en courbes, ses
entrées et ce qu'elle rend ; dans une fonction : la carte du programme, celles qui l'appellent et celles qu'elle appelle) ;
le cube à droite (l'étage 0, l'ADN du programme après F5, à plat ou en perspective, les mots de la fonction du curseur
en or) ; en bas les onglets Sortie, Terminal, Pas à pas, Arbre (les trois derniers : Ogmios 0.3) et les explications.
`vtx mots PROG.vtx` écrit les mots de Lugus et la carte (code.mots, code.carte) sans Rust : ce qu'Ogmios montre.

0.861 : **les boucles « en bandes » sur plusieurs fils** dans le code machine écrit par vtx (sans Rust) : chaque
morceau d'une boucle promise « en bandes » part dans un fil (Linux : clone ; Windows : CreateThread), la mémoire du
programme commune, une page créée sous un verrou ; la même empreinte qu'un seul fil (Gergovie : 877 ms par image sur
un fil, 581 ms sur deux cœurs). 0.875 : **les fils vivants** : l'équipe naît à la première boucle « en bandes » et dort
entre les suivantes (un événement de Windows, un futex sous Linux) au lieu d'être recréée à chaque boucle
(`exemples/fils_vivants.vtx`). **X11 sous Linux** : la fenêtre du code machine parle au serveur X sans bibliothèque
(`presenter()`, la souris, le clavier, `titre_fenetre`). **La graine** : `vtx installer [DOSSIER] [--essai]` (le seul
exécutable vtx s'installe : il se recopie, écrit Ogmios et le forge, pose les raccourcis « Ogmios vtx » et
l'association des fichiers `.vtx` ; `--essai` : ni raccourcis ni association). **Lugus écrit en vtx**
(`lugus/lugus.vtx`) : la machine de Lugus, une demi-instruction à la fois, sans Rust (le corpus de conformité de Lugus :
600/600, en code machine comme sur Lugus) ; `vtx lugus/essai.vtx code.mots` joue des mots de Lugus. Depuis la 0.939,
elle a aussi les fichiers, les dossiers, les arguments, les commandes et le réseau ; pas encore les cubes sur disque.
**Ogmios 0.3** : le pas à pas, sur Lugus écrit en vtx (dans Ogmios même) : F7 (la première fois : il compile avec la
table des lignes, `vtx pas PROG.vtx` → code.pas, puis s'arrête à la première ligne du programme ; ensuite une ligne, en
entrant dans les fonctions), F8 (une ligne par-dessus les appels), F9 (jusqu'au bout), F6 (arrêter) ; la ligne en
cours surlignée ; l'onglet Pas à pas : les registres, la console, les sorties ; les entrées : les nombres de la case
Entrées. Il lui faut le vtx en code machine (`vtx pas`). Pas encore : les variables par leur nom, le cube vivant.

0.862 : **les fonctions ADN**. `adn fonction f(a, b) { … }` : chaque réponse n'est calculée qu'une fois. Les paramètres
donnent une adresse (le hex) dans un cube (l'étage 2, la fréquence 5210) ; la réponse y est rangée et fixée (l'ADN :
aucun programme ne peut plus l'écrire) ; les appels suivants en reçoivent la copie (l'ARN).

```
adn fonction fib(n) {
    si n < 2 { retour n; }
    retour fib(n - 1) + fib(n - 2);
}
```

De un à quatre paramètres entiers, une réponse entière. À écrire quand la réponse ne dépend que des paramètres : le
compilateur ne le vérifie pas encore. Le cube garde 65 536 réponses ; au-delà, une réponse est recalculée (jamais
fausse). En code machine, une boucle « en bandes » qui appelle une fonction ADN tourne sur un seul fil ; dans la forge
(Rust), elle rompt la promesse « en bandes ». `exemples/fonction_adn.vtx`.

**Le partage** : dans le code machine écrit par vtx, une boucle « en bandes » n'est plus figée en douze parts ; un fil
par cœur de la machine, et chaque fil qui a fini prend le lot suivant (256 lots au plus). La lecture et l'écriture de la
mémoire ont un chemin court, sans verrou. **Un commentaire** est permis après un `importer "x.vtx";`.

0.863 : **le tas d'un moment**. `soit m = marquer_tas(); … rendre_tas(m);` rend d'un coup tout ce qui a été pris dans le
tas entre les deux (les textes d'une image, d'un tour de boucle). Rien de ce qui a été fait entre les deux ne doit plus
servir ensuite. (Depuis 0.864, le code machine a aussi son ramasse-miettes.)
**Un programme à fenêtre** (il nomme `titre_fenetre`) n'ouvre plus de console noire sous Windows, et ce qu'il lance non
plus ; une fenêtre réduite reste lisible. **Ogmios 0.4** (`ogmios/ogmios.vtx`) : la police quaternaire (un quit par point),
les menus, annuler et refaire, la sélection, chercher, le terminal, le plan ; la paillasse réécrit le texte, et montre
aussi les fonctions, instruction par instruction.

0.864 : **la mémoire et les cubes du code machine** (`vtx forger prog.vtx --x64 --seul`, sans Rust). Le **ramasse-miettes**
y travaille comme sur Lugus : seul, quand le tas se remplit, ou par `ramasser()`. Il regarde la pile et les registres du
processeur sans savoir ce qu'ils sont : un nombre qui ressemble à une poignée garde son bloc en vie, jamais l'inverse
(le nombre de mots libérés peut donc différer de celui de Lugus). **`proteger_zone(adresse, n)`** : les n mots à partir de
cette adresse longue tiennent des poignées (des textes, des tableaux rangés hors du tas) ; ce qu'ils tiennent reste. Sans
elle, un texte dont la seule poignée est à l'étage 1 ou 2 est libéré, comme sur Lugus. Un **cube sur le disque**
se relit au premier accès à l'une de ses pages : lui, son anti-cube et son ombre, accordés et réparés comme par Lugus, et
`etat_disque()` rend le même état ; `cube_mere("~NOM")` ouvre l'espace de l'utilisateur. Pendant qu'une boucle « en
bandes » se partage entre les fils, rien n'est ramassé ni relu du disque. **`ranger_cube` ne perd plus** les pages du
fichier que le programme n'avait pas touchées (Lugus les effaçait).

0.865 : **vtx se construit lui-même.** `vtx construire [DOSSIER]` refait vtx depuis ses sources, sans Python, sans Rust et
sans l'assembleur de GNU : les routines en assembleur (`forge/x64/*.s`) sont traduites par `forge/assembleur.vtx`,
recopiées dans `vtxc/vtxc128.vtx` avec le prélude (`vtxc/prelude.vtx`), le runtime et Ogmios ; puis vtx compile vtx,
jusqu'à ce que l'enfant soit identique à son parent, octet pour octet. Le résultat : `vtx_neuf`. `--verifier` dit seulement
si `vtxc128.vtx` est à jour. **Les exécutables** : le code n'est plus modifiable ni les données exécutables (Windows et
Linux) ; sous Windows, les bibliothèques sont nommées dans la table d'import (plus de LoadLibrary), et chaque programme
porte l'icône du cube, sa version et un manifeste qui ne demande aucun droit d'administrateur.

0.866 : **Gobatix 0.1** (`gobatix/gobatix.vtx`), le modeleur : sculpter et peindre dans un cube de 256 × 256 × 256 points,
où l'adresse #XXYYZZ d'un point est sa place ; creuser pose de l'antimatière (l'octet haut du mot), que « Rendre » retire.
**Sucellos** (`sucellos/sucellos.vtx`), la boîte à outils d'interface : `su_ouvrir(l, h)`, `su_carton`, `su_texte`,
`su_bouton`, `su_curseur`, `su_commande_en`, `su_montrer()` (code machine ; l'image est le cube de fréquence 240 à l'étage 2).
**Un arrêt dit sa ligne** : dans le code machine, un indice hors du tableau, une adresse impossible ou une écriture dans
l'ADN donnent la ligne, et le fichier s'il est importé. **Un nom déjà pris** par le langage (« ou », « donnees ») est nommé dans
l'erreur. Corrigé : `horloge()` faussée, en code machine, dès qu'un fichier était ouvert ; les couleurs de `presenter()` avec `dunon;`.

0.867 : **les erreurs parlent**. Une erreur de compilation montre la ligne du programme, et propose le nom connu le plus proche
(« vouliez-vous dire « longueur » ? ») ; un indice hors du tableau dit l'indice et la taille, aussi en code machine ; l'erreur
dite après le chargement du prélude donne la bonne ligne quand le programme importe des fichiers. **Gobatix 0.2** : la
finesse (256, 512 ou 1024 points de côté : 1, 8 ou 64 cubes, une fréquence chacun) ; chaque bloc de 8 x 8 x 8 points a une
des quatre valeurs (inconnu : vide, vrai : plein, faux : creusé, variable : le bord), et seul le bord garde ses points. **Le
Druide de Gobatix** : `gobatix --potion RECETTE.potion SORTIE` joue une recette (le langage est décrit en tête de
`gobatix/druide.vtx`), écrit SORTIE.gob et SORTIE.png, et juge l'objet en quatre valeurs.

0.868 : **Gobatix 0.3** : dix pinceaux (poser, creuser, lisser, peindre, rendre, gonfler, aplatir, tirer, relief, graver) ; quinze
matériaux, dont le dessin se calcule là où on regarde (le numéro du matériau est dans les bits 48 à 55 du point) et penche la
lumière ; le pinceau « Relief » le sculpte pour de bon ; cinq vues (matière, argile, polygones, profondeur, anti-cube) ; la
maille règle la tessellation, et « Maillage .obj » écrit les polygones montrés. Le Druide apprend (« apprends NOM »).
**Corrigé** : en code machine et avec `dunon;`, une fonction qui calcule en flottants pouvait abîmer deux variables de la fonction
qui l'appelle (depuis 0.859i).

**Octet par octet** : le nom « octets:NOM » ouvre un fichier sans le lire comme un texte (`ouvrir_lecture("octets:" + nom)`,
`ouvrir_ecriture("octets:" + nom)`) : `lire_car` et `ecrire_car` y passent des octets, de 0 à 255. Exemple : `exemples128/un_bit.vtx`.

0.869 : **effacer un fichier** (code machine) : `ouvrir_lecture("efface:" + nom)` l'efface et rend 0, ou -1 s'il n'y est pas.

## 15. Les tableaux de structures (0.933)

`Nom[]` est un tableau dynamique de références à la structure `Nom`. Ses cases se lisent comme des `Nom` (`t[i].champ`,
`pour p dans t`), et seul un `Nom` (ou `nul`) y entre. Il se déclare, se reconnaît à ses valeurs écrites, se passe à une
fonction, en revient, et peut être le champ d'une structure (une structure peut avoir un tableau d'elle-même) :

```
structure Outil { nom: texte; rayon; }
structure Salle { nom: texte; outils: Outil[]; }

fonction plus_grand(t: Outil[]): Outil {
    soit m: Outil = nul;
    pour o dans t {
        si m == nul || o.rayon > m.rayon { m = o; }
    }
    retour m;
}

fonction principal() {
    soit forge = Salle { nom: "Forge", outils: [Outil { nom: "poser", rayon: 24 }] };
    ajouter(forge.outils, Outil { nom: "lisser", rayon: 40 });
    soit maison: Salle[] = [forge];
    afficher(maison[0].outils[1].nom, plus_grand(forge.outils).rayon);     // lisser 40
}
```

- `ajouter`, `inserer`, `retirer`, `enlever`, `indice`, `contient`, `longueur`, `copie` s'appliquent ; `retirer` et
  `enlever` rendent un `Nom`. `trier` et `somme` sont refusés (une structure n'a pas d'ordre ni de somme).
- Refusé, et dit de même par les deux compilateurs : un autre type dans le tableau (« un tableau de Pt ne reçoit que
  des Pt, pas une référence à Q ») ; un tableau d'une structure passé là où une fonction attend celui d'une autre
  (« « f » attend un tableau de Q, pas un tableau de Pt »).
- C'est une écriture vérifiée : le tableau est rangé comme tout tableau dynamique (une poignée et des mots), les deux
  passages (`__lire_ref:Nom`, `__ranger_ref:Nom`) n'écrivent aucune instruction. Les mêmes mots qu'un tableau d'entiers ;
  Lugus, la forge et le code machine (avec et sans `dunon;`) donnent la même sortie ; le ramasse-miettes garde ce que
  le tableau tient. Les structures d'un module importé `comme` s'écrivent `geo.Pt[]`.
- Pas encore : un tableau de tableaux de structures (`Pt[][]`) ; `soit t = [];` sans type reste un tableau d'entiers
  (il faut écrire `soit t: Pt[] = [];`).
- Exemple : `exemples128/tableaux_structures.vtx` ; test : `tests/test_tableaux_structures.py`.

## 16. Les énumérations et « selon » par valeur (0.935)

Une **énumération** nomme des entiers : la première valeur vaut 1, chacune la précédente plus un, et `=` en donne une.
On les écrit `Outil.pinceau` ; le nom de l'énumération sert aussi de type (c'est un entier : ni instruction ni place
de plus).

**0 est l'inconnu** (0.936, décision du créateur) : la valeur jamais posée, comme `nul` et le logique `inconnu` (une
mémoire à zéro ne dit rien). Aucune valeur d'une énumération ne vaut 0 (`= 0` est refusé), `Outil.inconnu` vaut 0, et
un champ `outil: Outil` que personne n'a rempli est inconnu, pas le premier outil.

```
enumeration Outil { pinceau, gomme, pipette, remplir = 10 }
enumeration Salle { forge, atelier, chaudron }

structure Geste { outil: Outil; rayon; }

fonction salle_de(o: Outil): Salle {
    selon o {
        pinceau, gomme, remplir { retour Salle.atelier; }
        pipette { retour Salle.chaudron; }
        inconnu { retour Salle.inconnu; }       // le geste dont l'outil n'a jamais été posé
    }
    retour Salle.forge;
}
```

**`selon` par valeur.** Ses étiquettes disent le genre du `selon` :
- seulement `vrai`, `faux`, `inconnu`, `variable` (et `autre`) : un logique, ou la valeur sue d'un entier (section 6 bis),
  comme avant ;
- sinon, des **cas par valeur** : un nombre (`0`, `-1`), une constante (`RAYON_MAX`), une valeur d'énumération
  (`Outil.gomme`), ou, quand le `selon` porte sur une énumération, le nom nu (`gomme`) et `inconnu` (la valeur 0).
  Plusieurs étiquettes par branche, séparées par des virgules ; `autre` prend le reste ; sans `autre`, une valeur non
  nommée ne joue rien.
- Un `selon` qui ne nomme que `inconnu` et `autre` est la valeur sue, sauf sur une expression dont le compilateur
  connaît l'énumération (0.937, voir plus bas) : là, ce sont des cas par valeur, et `inconnu` est la valeur 0.

```
fonction taille(r): texte {
    selon r {
        0 { retour "rien"; }
        1, 2, 3 { retour "fin"; }
        RAYON_MAX { retour "le plus grand"; }
        autre { retour "moyen"; }
    }
    retour "";
}
```

**Le cas oublié.** Sur une énumération, sans `autre`, chaque valeur doit avoir sa branche, **`inconnu` compris** : le
compilateur refuse et nomme celles qui manquent (« ce « selon » sur Outil oublie inconnu, pipette : ajoute leurs
branches, ou « autre » »). Pour dire
« rien dans les autres cas », on écrit `autre { }` : c'est un choix lu, pas un oubli. C'est le principe de `selon` sur
un logique (traiter les quatre cas), appliqué à un ensemble fermé que le programmeur a déclaré lui-même.

Refusés, et dits de même par les deux compilateurs : une valeur qui a déjà sa branche ; un `selon` qui mêle des
logiques et des nombres, ou deux énumérations ; un nom nu qui n'est ni une constante ni une valeur d'énumération, ou
qui est la valeur de deux énumérations (« écris A.y ») ; une étiquette qui n'est pas une valeur écrite (`z + 1`) ;
deux valeurs égales dans une énumération.

- Rendu comme une suite de `si` sur la valeur calculée une fois : les mêmes mots par vtx128.py et vtxc128 ; Lugus, la
  forge et le code machine (avec et sans `dunon;`) donnent la même sortie.
- Une énumération d'un module importé `comme geo` s'écrit `geo.Outil.pinceau`, et `geo.Outil` comme type.
- Si une constante porte le même nom qu'une valeur, le nom nu dans une branche est la constante : écrire `Outil.x`.
- `afficher(o)` écrit le nombre ; le nom : `Outil.nom(o)` (0.938, voir plus bas). Pas encore : un tableau d'`Outil`.
- Exemple : `exemples128/enumerations.vtx` ; test : `tests/test_enumerations.py`.

**Le vrai type (0.937).** Une place déclarée d'une énumération ne reçoit qu'une valeur de cette énumération, ou son
inconnu : une variable (`soit x: Outil = …`, puis `x = …`), un paramètre (l'argument d'un appel), un champ (à la
construction et à l'écriture), le résultat d'une fonction (`retour`). Une valeur d'`Outil`, c'est `Outil.gomme`,
`Outil.inconnu`, une variable ou un paramètre `Outil`, l'appel d'une fonction qui rend un `Outil`, un champ `Outil`.
`soit y = o;` prend le type de `o`. Un entier, ou une valeur de `Salle`, est refusé :

```
soit x: Outil = 2;              // refusé : « x » attend un Outil (Outil.… ou Outil.inconnu), pas un entier
soit s: Salle = Outil.gomme;    // refusé : … pas une valeur de Outil
soit n = Outil.gomme + 1;       // permis : une énumération est un entier ; n en est un, pas un Outil
```

Le sens inverse reste libre (un `Outil` est un entier : il se compte, s'affiche, se compare). Un `selon` sur une
expression d'énumération connue sait son type : ses branches sont des valeurs de cette énumération (un nombre, ou la
valeur d'une autre, est refusé), et le cas oublié est demandé même quand il ne nomme que `inconnu`. Une fonction peut
être appelée avant d'être écrite : le compilateur lit d'avance, sur les jetons, l'énumération de son résultat et de ses
paramètres. Comme le relatif, un nom de champ d'une énumération dans une structure et d'un autre type dans une autre est
refusé (« donne-leur deux noms »). Rien de plus dans les mots : la vérification se fait à la lecture, dans les deux
compilateurs, qui disent les mêmes refus.

**Le nom, l'entier, le texte (0.938).** Trois mots, pour chaque énumération :

```
afficher(o);                        // « gomme » (0.940 : une valeur se montre par son nom) ; entier(o) : son nombre
afficher(Outil.nom(o));             // le même texte ; « inconnu » pour 0 ; « ? » pour un nombre qui n'est à personne
soit lu: Outil = Outil.de(7);       // l'entier 7 en Outil : pipette ; inconnu si aucune valeur ne vaut 7
soit dit: Outil = Outil.du_nom("gomme");   // le texte en Outil ; inconnu si aucun nom ne convient
```

`Outil.de` et `Outil.du_nom` rendent un `Outil` : c'est par là qu'une valeur lue dans un fichier entre dans le type.
Un champ, une valeur qui s'appellerait `nom` reste possible (`Outil.nom` sans parenthèse). Seules les fonctions
employées sont écrites, à la fin du programme.

## 17. Le relatif dans les structures et les tableaux (0.936)

Un champ peut être `relatif`, et un tableau dynamique peut être un tableau de relatifs (`relatif[]`, en variable, en
paramètre, en résultat, en champ). Leur lecture est relative : `<`, `<=`, `>`, `>=`, `/`, `%`, `>>`, `min` et `max`
comptent le signe, et ce qui en est calculé est relatif.

```
structure Pos { x: relatif; y: relatif; }

fonction milieu(a: Pos, b: Pos): Pos { retour Pos { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }

fonction le_plus_bas(t: relatif[]): relatif {
    soit m = t[0];
    pour v dans t { si v < m { m = v; } }         // v est relatif : il vient d'un tableau de relatifs
    retour m;
}

fonction principal() {
    soit c = milieu(Pos { x: -10, y: 4 }, Pos { x: 3, y: -7 });
    afficher(c.x, c.y, c.x < 0);                    // -3 -1 1
    soit t: relatif[] = [5, -3, 8, -12, 1];
    trier(t);                                       // -12 -3 1 5 8
    afficher(le_plus_bas(t), t[3] / 4);             // -12 1
}
```

- Le genre d'un champ se lit à son nom : un nom de champ `relatif` dans une structure et d'un autre type dans une autre
  est refusé (« le champ « x » est d'un autre type dans B et relatif dans A : donne-leur deux noms »), pour que le signe
  ne se perde jamais sans le dire.
- `trier` trie en signé (il le faisait déjà pour tout tableau d'entiers) ; `somme`, `ajouter`, `indice`, `contient`
  s'appliquent tels quels.
- Toujours une passe de nommage (`typer_relatifs`), dans vtx128.py et vtxc128 : les mêmes mots ; la machine Rust, la
  forge et le code machine (avec et sans `dunon;`) donnent la même sortie.
- Pas encore : `pour x dans t` d'un tableau dont le compilateur ne voit pas la source (une valeur rendue par une
  fonction sans type) reste un entier. (0.938 : `relatif[][]`, `copie` et `retirer` d'un tableau de relatifs.)
- Exemple : `exemples128/relatifs.vtx` ; test : `tests/test_relatifs.py`.

## 18. Les tableaux de tableaux, texte[] (0.938)

```
soit m: flottant[][] = [[1, 2], [3.5, 4]];     // les entiers écrits deviennent des flottants, à tous les niveaux
m[0][1] = 7;  ajouter(m, [1, 1]);  ajouter(m[2], 0.5);
soit noms = [["un", "deux"], ["trois"]];       // texte[][], sans l'écrire
fonction dire(t: texte[]) { pour i, mot dans t { afficher(i, mot); } }
structure Grille { notes: flottant[]; cases: Pt[][]; signes: relatif[][]; }
```

- `[]` se répète après `entier`, `flottant`, `logique`, `relatif`, `texte` et un nom de structure : une variable, un
  paramètre, un résultat, un champ. `m[0]` est un tableau du type de ses cases, `m[0][1]` une valeur.
- **`texte[]`** s'écrit enfin (avant : seulement deviné). `trier`, `contient` et `indice` d'un tableau de textes comparent
  ce que disent les textes (avant : leur adresse) ; `retirer` et `copie` gardent le type ; `somme` est refusé.
- **Le type attendu** : un tableau écrit prend le type de la place qui le reçoit (un `soit` typé, `=`, un argument, un
  `retour`, un champ, une case, `ajouter`). `f([1, 2])` là où `f` attend un `flottant[]` range bien des flottants.
- Un tableau d'un autre type est refusé, avec les deux types : « l'argument 1 de f attend un flottant[][], pas un
  texte[] ».
- **`pour i, x dans t`** : `i` le rang, `x` la case.
- Rien de plus dans les mots : un tableau de tableaux est un tableau de poignées ; `m[i][j]` est vérifié deux fois.
- Exemple : `exemples128/tableaux_de_tableaux.vtx` ; test : `tests/test_tableaux_938.py`.

## 19. Les constantes tableaux (0.938)

```
constante NOMS = ["forge", "atelier", "chaudron"];
constante SENS = [-1, 0, 1];                    // un nombre négatif écrit : des relatifs
constante SALLES = [Salle { nom: "un", cote: 3 }, Salle { nom: "deux", cote: 4 * N }];
constante MELS: flottant[][] = [[1, 2], [3]];   // le type s'écrit quand il ne se devine pas
```

- Le tableau est fabriqué une fois, au début de `principal`, s'il est employé ; le ramasse-miettes le garde. Chaque
  lecture coûte une lecture de plus que celle d'une variable (la poignée est à une place fixe, @3[14680256…]).
- Il ne contient que des valeurs écrites : nombres, textes, logiques, calculs de constantes, structures, tableaux, une
  autre constante. 256 constantes tableaux au plus.
- **Il ne change pas** : `NOMS[0] = …`, `ajouter(NOMS, …)`, `SALLES[0].cote = …` sont refusés à la compilation
  (« copie(NOMS) en donne une qui change ») ; par un détour (une fonction qui la reçoit et l'écrit), l'écriture arrête la
  machine : la poignée, les cases et les structures sont de l'ADN. `copie` ne copie que le premier niveau : les tableaux
  et les structures qu'il contient restent de l'ADN. Le tableau rangé dans le champ d'une structure n'est pas fixé.
- Exemple : `exemples128/constantes_tableaux.vtx` ; test : `tests/test_tableaux_938.py`.

## 20. La ligne juste dans un programme à modules (0.938)

Un `t[i]` hors du tableau dit la ligne dans son fichier, et le module : « ligne 5 de c.vtx » (le code machine, la machine
Python), « ligne 5 du module 2 » (la machine Rust : le rang du fichier dans l'ordre où les `importer` le rencontrent).
Dans les mots, la ligne tient sur 16 bits et le module sur 8 ; les deux compilateurs donnent les mêmes mots. Une erreur de
compilation après un `importer` dit aussi la ligne du fichier. Test : `tests/test_lignes_modules.py`.

## 21. Un programme est aussi un module (0.939)

Un fichier qui a sa `fonction principal()` se lance, et s'importe aussi tel quel :

```
// cercle.vtx
fonction aire(r: flottant): flottant { retour pi() * r * r; }
exemple aire(1.0) == pi();

fonction principal() { afficher("un cercle de rayon 2 : ", aire(2.0)); }
```

```
importer "cercle.vtx" comme c;
fonction principal() { afficher(c.aire(10.0)); }
```

- Le `principal` du programme l'emporte ; celui d'un fichier importé est laissé de côté (avec ou sans `comme`). Un
  programme qui n'en a pas prend celui du fichier qu'il importe.
- **Les exemples et les promesses d'un module** sont jugés avec le programme. L'erreur dit le fichier : « erreur
  cercle.vtx, ligne 3 : l'exemple … est faux ».
- **`dunon;`** (les nombres de 64 bits) se décide dans le programme. Un module qui commence par `dunon;` dans un programme de
  128 bits est refusé, et c'est dit : ses calculs changeraient de sens. Il s'importe dans un programme qui commence lui aussi
  par `dunon;`.
- **Un module peut avoir son tas.** S'il écrit sa propre `fonction nouveau(n)`, ses structures s'y logent, et pas dans le tas du
  programme. C'est ce que fait le compilateur : l'outil vtx l'importe, et chacun garde sa mémoire.

**Le texte assemblé.** Un programme et tous ses modules tiennent dans un seul texte : chaque morceau commence par une ligne
`__segment N NOM` (N : la ligne où reprend ce fichier). Compilé seul, sans aucun autre fichier, ce texte redonne les mêmes
mots, et les mêmes messages avec les mêmes lignes. Il ne s'écrit pas à la main : c'est ce qu'un ADN garde d'un programme à
modules.

Tests : `tests/test_programme_module.py`.

## 22. L'outil vtx : tout dans un seul exécutable (0.939)

`vtxc/vtx.vtx` est l'outil. Il importe le compilateur, le lecteur d'ADN et la machine des mots, tous écrits en vtx, et se
forge lui-même (`vtx construire`). Il ne demande ni Rust, ni Python, ni assembleur, ni aucun autre fichier.

| Commande | Effet |
|---|---|
| `vtx PROG.vtx [ARGUMENTS…]` | les exemples rejoués, les promesses vérifiées, puis forgé en code machine à côté du texte, et lancé |
| `vtx PROG.adn [ARGUMENTS…]` | un ADN (ou un `.arn`, un `.hex`, un `.cub`) : vérifié, réparé s'il le faut, puis lancé |
| `vtx forger PROG.vtx [-o EXE] [--windows \| --linux]` | l'exécutable, pour ce système ou pour l'autre |
| `vtx juger PROG.vtx` | les exemples et les promesses, rien d'autre |
| `vtx compiler PROG.vtx [PROG.mots]` | les mots de 128 bits |
| `vtx ranger PROG.vtx [PROG.adn]` | l'ADN : les mots, leurs trois témoins, le texte, les modules, la carte |
| `vtx relire PROG.adn [COPIE.adn]` | vérifié et réparé ; la copie est saine |
| `vtx eprouver PROG.adn [ARGUMENTS…]` | ce qu'il rend, noté dans l'ADN ; sans arguments : ses épreuves rejouées (section 25) |
| `vtx apprendre PROG.adn [ARGUMENTS…]`, `vtx oublier PROG.adn` | ses souvenirs gardés dans l'ADN pour les lancements suivants, ou retirés (section 25) |
| `vtx pourquoi PROG [NOM] [ENTRÉES…]` | d'où vient ce que le programme montre, ou la variable NOM : de ligne en ligne, jusqu'aux constantes et aux entrées (section 31) |
| `vtx refaire PROG.adn [NOUVEAU.adn]` | un ADN abîmé au-delà de ses témoins, refait depuis son texte si celui-ci est vrai (section 32) |
| `vtx transcrire PROG.adn [PROG.mots \| PROG.arn]` | vérifié, réparé, transcrit ; son texte et sa carte vérifiés |
| `vtx arnc PROG.vtx`, `vtx retrotranscrire PROG.arn` | le programme né en ARN, puis rendu à l'ADN |
| `vtx hex BRIN`, `vtx cube BRIN [FRÉQUENCE]` | chaque mot à sa place du cube ; le brin rangé dans des cubes |
| `vtx carte PROG [--tout]` | ce qu'est chaque fonction, ce qu'elle touche, qui l'appelle (un texte, un ADN, un ARN) |
| `vtx cataloguer DOSSIER`, `vtx empreinte MODULE.vtx…`, `vtx morceaux PROG.vtx` | les modules, leurs empreintes, leurs molécules |
| `vtx installer`, `vtx construire`, `vtx graine`, `vtx mots`, `vtx pas`, `vtx version`, `vtx aide` | l'outil lui-même |

Ce sont les mêmes phrases et les mêmes octets que la machine Rust (lugus.exe), qui sert maintenant de témoin.

**Juger avant de forger.** Un exemple faux ou une promesse rompue arrête tout, et l'exécutable n'est pas écrit :

```
erreur ligne 4 : l'exemple « g(2) == 7 » est faux : le côté gauche vaut 6
vtx : compilation arrêtée
```

**Un ADN se lance seul.** Il porte son texte et celui de ses modules : copié sur une autre machine, sans aucun autre fichier, il
se lance. vtx le vérifie d'abord avec ses trois témoins et répare ce qui s'est abîmé, puis il cherche ce que valent ses mots :

1. son texte est le bon (son **sceau** le reconnaît, ou bien il redonne exactement les mêmes mots) : il est forgé en code
   machine, et l'exécutable est gardé dans l'atelier (`~/.vercintorix/arn`, un par nom), relu avant chaque lancement. Le
   premier lancement prend un tiers de seconde, les suivants 25 millièmes ;
2. son texte a été retouché, ou il n'en a pas (un `.hex`, un `.cub`) : ses mots, eux, sont vérifiés. Ils sont joués par la
   machine des mots écrite en vtx, plus lente (4 à 5 millions d'instructions par seconde), et vtx dit pourquoi.

Le **sceau** est la signature du texte, écrite au rangement (l'intron `sceau`). Il sert quand le compilateur a changé depuis :
les mots recompilés diffèrent, mais le texte est toujours celui du rangement. Ce n'est pas une signature d'auteur : il dit
« ce texte n'a pas changé », pas « ce texte est de telle personne ».

**Un mot mal écrit** se dit : « vtx : « rangr » n'est ni un verbe, ni un programme … vouliez-vous dire « ranger » ? ». Une
commande qui échoue rend le code 1 ; `vtx PROG.vtx` et `vtx PROG.adn` rendent le code du programme.

Pas encore dans l'outil : le débogueur (Ogmios l'a : `vtx pas`), et la patrouille pendant qu'un ADN est joué mot à mot.

Tests : `tests/test_outil_vtx.py`, `tests/test_construire.py`.

## 23. La portée d'une variable : son bloc (0.940)

Une variable vit dans le bloc où `soit` (ou `pour`) la déclare. **Une fois ce bloc fermé, son nom peut resservir**, avec un autre
type s'il le faut : c'est une autre variable.

```
fonction signe(n): texte {
    si n == 0 { soit t = "zéro"; retour t; }
    si n > 5 { soit t = 2 * n; retour "grand " + t; }
    soit t = 1.5;
    retour "petit " + t;
}
```

- Deux `soit x` dont le premier vit encore (dans le même bloc, ou dans un bloc qui l'entoure) sont refusés : « variable déjà
  déclarée ». C'est voulu : `soit` écrit par erreur à la place de `x = …` ne passe pas inaperçu. Un paramètre compte comme une
  variable du bloc de la fonction.
- Deux boucles `pour x dans …` peuvent prendre le même nom sur des tableaux de types différents.
- **Une variable lue hors de son bloc** (`pour i dans 0..3 { } afficher(i);`) reste permise, comme avant : dans cette fonction, ce
  nom-là garde l'ancienne règle, un seul `soit`. Depuis la 0.957, elle doit aussi avoir sûrement une valeur (section 46).

Les deux compilateurs font la même réécriture des jetons (`portees`) : la deuxième variable s'appelle « x·2 » pour eux, et les
messages disent toujours `x`. Test : `tests/test_portee.py`.

## 24. Une valeur se montre comme elle s'écrit (0.940)

`afficher`, `ecrire`, `texte` et `+` avec un texte montrent ce que tient un tableau, une structure, une énumération :

```
afficher([1, 2, 3]);                    // [1, 2, 3]
afficher(["un", "deux"], [1.5, 2.0]);   // ["un", "deux"] [1.5, 2.0]
afficher([[1, 2], [3]]);                // [[1, 2], [3]]

structure Point { x: flottant, y: flottant }
structure Trait { de: Point, vers: Point, outil: Outil, nom: texte }
soit t = Trait { de: Point { x: 1.0, y: 2.0 }, outil: Outil.gomme };
afficher(t);                            // Trait { de: Point { x: 1.0, y: 2.0 }, vers: nul, outil: gomme, nom: nul }
afficher([t.de, Point { x: 3.0 }]);     // [Point { x: 1.0, y: 2.0 }, Point { x: 3.0, y: inconnu }]
soit d = "de " + t.de + " avec " + t.outil;
```

- **Un tableau** : le compilateur le sait par le type de la variable (`flottant[]`, `texte[]`, `logique[]`, `entier[]`, `relatif[]`,
  les tableaux de tableaux), d'un paramètre, d'un résultat, d'un champ ; ou parce qu'elle a reçu un tableau écrit, `tableau(n)`, une
  copie. Une poignée qu'il ne connaît pas comme un tableau (un paramètre sans type) s'écrit comme un nombre : donnez-lui son type.
- **Une structure** : son nom, puis chaque champ. Un texte est entre guillemets ; ce qui n'a jamais été posé se voit : `nul` pour une
  référence, un texte, un tableau ; `inconnu` pour un flottant, un logique, une énumération. Une structure dans une autre se montre
  aussi, sur quatre niveaux ; au-delà, `Noeud { … }` : une chaîne qui tourne en rond ne fait pas tourner le programme.
- **Une énumération** : le nom de sa valeur (`gomme`) ; `entier(o)` donne son nombre.
- `[p, q]`, où `p` et `q` sont des `Point`, est un `Point[]`.
- Montrer une structure ne laisse rien dans le tas : les morceaux de texte sont rendus.

Les fonctions qui montrent une structure ne sont écrites que si le programme en montre une : un programme qui n'en montre pas garde
ses mots. Une valeur qui n'est pas du type attendu le dit avec les deux types : « une valeur de type flottant ne va pas là où l'on
attend un entier : entier(…) la convertit ». Exemples : `exemples128/montrer_tableaux.vtx`, `exemples128/montrer_structures.vtx`.
Test : `tests/test_montrer.py`.

## 25. Ce qu'un ADN garde de ses lancements (0.940)

**Les épreuves.** `vtx eprouver roue.adn 70` lance le programme, montre ce qu'il rend, et le note dans l'ADN avec ses arguments.
`vtx eprouver roue.adn` rejoue tout ce qui est noté :

```
l'épreuve 1, roue.adn : vrai, ce qu'il rendait le 22 décembre 2026
l'épreuve 2, roue.adn 70 : faux
    ligne 2, attendu : « et 455 tours par kilomètre »
    ligne 2, obtenu  : « et 455 tours au kilomètre »
les épreuves de roue.adn : 1 tenue(s) sur 2
```

- Ce qui est comparé : le code de sortie et tout ce que le programme écrit (l'empreinte), ligne par ligne pour les deux cents
  premières. Le code de `vtx eprouver` est 1 si une épreuve n'est pas tenue.
- Une épreuve est jouée deux fois avant d'être notée : ce qui change d'une fois à l'autre (l'heure, une durée, le hasard) ne se note
  pas.
- **L'hérédité** : `vtx ranger` d'un programme changé garde les épreuves de l'ADN d'avant. On change le programme, on range, on
  éprouve : ce qui a bougé se voit. `--refaire` prend le nouveau résultat pour juste, `--oublier` retire les épreuves ; `""` note un
  lancement avec un argument vide.
- L'ADN les porte : elles se rejouent sur une autre machine, sous Windows comme sous Linux.

**Les souvenirs.** Un atome lourd d'une réaction (l'appel d'une fonction pure qui boucle) garde ce qu'il a déjà calculé. `vtx apprendre
PROG.adn` lance le programme et range ces souvenirs dans l'ADN (l'intron `epigenome`) : au lancement suivant, en code machine, rien
de ce qui a déjà été calculé ne l'est de nouveau. Ils sont liés à la signature des mots, et ont la leur : un souvenir abîmé fait oublier
tout l'épigénome, il n'est jamais lu de travers. `vtx oublier PROG.adn` les retire.

Test : `tests/test_epreuves.py`.

## 26. Un programme en code machine se surveille (0.940)

- **Il se relit avant de partir** : tout son code contre sa signature (un vingtième de milliseconde pour un petit programme). Un seul
  bit changé dans le fichier, et il ne part pas : « cet exécutable est abîmé ». Il se relit à la fin : un code abîmé en mémoire
  pendant l'exécution, et le résultat n'est pas rendu pour bon.
- **Un isotope lourd** (`-> a lourd`) : la réaction qui le porte se relit chaque fois qu'on y entre et qu'on en sort ; abîmée, elle
  arrête le programme.
- **Une récursion sans fin** s'arrête : « trop d'appels les uns dans les autres (une récursion sans fin ?) », avec sa ligne, et ce que
  le programme avait écrit sort. Avant, il tombait sans un mot. La pile a huit millions d'octets : à peu près cent mille appels.
  Lugus aussi s'arrête (quatre millions de mots).

Tests : `tests/test_patrouille_x64.py`, `tests/test_recursion.py`.

## 27. Une fonction en valeur garde son type (0.940)

Une variable qui reçoit une fonction, nommée ou sans nom, prend **tout son type** : ses arguments sont convertis, son résultat garde
le sien. Rien à écrire :

```
fonction moitie(x: flottant): flottant { retour x / 2.0; }
fonction noms(n): texte[] { retour ["a" + n, "b"]; }

soit g = moitie;            // g : fonction(flottant): flottant
afficher(g(5));             // 2.5 : le 5 est converti
soit r = noms;
afficher(r(3)[0], r(4));    // a3 ["a4", "b"]
soit f = fonction(x: flottant) { afficher(x * 2.0); };
f(3);                       // 6.0
```

Avant, sans type écrit, un flottant passait par là comme un entier et en revenait de même : `g(5.0)` rendait un nombre faux, sans
rien dire. C'est la plus vieille des erreurs trouvées en décembre (0.6w).

- **Un champ, un résultat** qui tient une fonction s'appelle directement : `bouton.geste(2.0)`, `choisir()(4.0)`. Une case de tableau ne
  dit pas le type de ce qu'elle tient : `soit f: fonction(flottant): texte = fs[1];`, puis `f(2.0)` (le compilateur le demande).
- Une fonction donnée là où un autre type est attendu est refusée, sans nom comprise : « cette fonction sans nom ne convient pas à
  fonction(flottant): flottant : elle est fonction(entier): entier ».
- Un paramètre sans type (`fonction repete(n, geste)`) reçoit n'importe quelle fonction ; ses arguments passent tels quels : écrivez
  son type dès qu'un flottant, un texte ou un tableau y passe.
- **Une virgule entre deux arguments** : `f(a b)` est refusé (il passait deux arguments, sans rien dire).
- `selon f() { vrai(v) { … } }` : `v` vit dans sa branche ; deux `selon` peuvent prendre le même nom pour des valeurs de types
  différents. Une fonction à état (`: T?`) rend aussi un tableau, un texte, une structure.

Test : `tests/test_fonctions_valeurs.py`.

## 28. L'ordre des déclarations ne compte pas (0.941)

Une fonction pouvait déjà en appeler une autre écrite plus loin. C'est vrai de tout le reste : constantes, structures, énumérations,
tableaux. On peut commencer par `principal`, et ranger les réglages à la fin :

```
fonction principal() {
    soit s = Salle { nom: "forge", mode: Mode.nuit };
    afficher(s, LARGEUR);
}
structure Salle { nom: texte, mode: Mode }
enumeration Mode { jour, nuit }
constante LARGEUR = MARGE * 2 + 10;
constante MARGE = 5;
```

- Le compilateur lit d'abord toutes les déclarations du programme, où qu'elles soient, puis les fonctions. Une déclaration qui en nomme
  une autre, plus loin, la fait lire à ce moment-là.
- **Ce qui est refusé** : une constante qui se définit par elle-même (« « A » se définit par elle-même ») ; une structure écrite deux
  fois ; un champ écrit deux fois dans une structure ; une constante écrite deux fois avec deux valeurs (avant, la seconde remplaçait la
  première à partir de sa ligne, sans rien dire). La même valeur deux fois passe : deux modules peuvent avoir la même constante. Les
  constantes du langage (`CPU`, `GPU`, `PARTAGE`, `DISQUE`) se remplacent.
- Une constante d'énumération garde son type : `constante DEPART = Outil.gomme;` est un `Outil`.
- Les programmes d'avant restent acceptés.

Test : `tests/test_ordre.py`.

## 29. nul : une référence nulle s'arrête, et dit sa ligne (0.941)

`nul` est ce qui n'a jamais été posé : une référence, un texte, un tableau sans valeur. Il se montre (« nul »), il se compare (il n'est
égal qu'à `nul`). Il n'a ni champ, ni case, ni longueur :

```
structure P { nom: texte, suite: P }
soit p = P { };
afficher(p.nom);                 // nul
si p.nom == "Paul" { … }         // faux
afficher(p.suite.nom);           // erreur : une référence nulle : nul n'a ni champ, ni case, ni longueur
                                 //   ligne 5
```

Avant, Lugus lisait là le début du code du programme (un nombre faux, sans rien dire), et le code machine lisait zéro ; une écriture
allait à l'adresse 0. Les six machines disent maintenant la même chose : la machine Rust et sa traduction, la machine Python, la machine
écrite en vtx, le code machine (avec la ligne), la forge en Rust.

- **Comment** : les 64 premiers mots de l'étage 0 (le début du code) ne se lisent ni ne s'écrivent par un programme. L'adresse de `nul`
  est 0 ; un champ de `nul` tombe dans ces 64 mots. Le code machine regarde l'adresse dans la routine qui lit la mémoire : deux
  instructions. Les textes d'un programme tout petit commencent au mot 64.
- `tracer;` fait de cette erreur une erreur qui se rattrape.
- Le 65e champ d'une très grande structure n'est pas vu : il tombe après ces 64 mots. Le voir demanderait une lecture de plus à chaque
  accès à un tel champ, dans tous les programmes, pour un cas qui ne se rencontre guère.

Test : `tests/test_nul.py`.

## 30. Un tableau d'une énumération : `Outil[]` (0.942)

```
enumeration Outil { pinceau, gomme, pipette }
structure Boite { nom: texte, outils: Outil[] }

fonction derniers(os: Outil[]): Outil[] { … }

soit os: Outil[] = [Outil.pinceau, Outil.gomme];
ajouter(os, Outil.pipette);
os[0] = Outil.gomme;
pour o dans os { afficher(o); }      // gomme, gomme, pipette : o est un Outil
afficher(os);                        // [gomme, gomme, pipette]
```

- Un `Outil[]` s'écrit partout où un type s'écrit : une variable, un paramètre, un résultat, un champ, une constante ; `Outil[][]` aussi.
  Sans type écrit, `soit os = [Outil.gomme];` en est un.
- Seul un `Outil` y entre : « dans « os », une case attend un Outil » pour un nombre ou une valeur d'une autre énumération. `os[i]` est
  un `Outil`, et `selon os[i] { … }` le sait.
- Une case jamais posée est `inconnu` (0), comme toute énumération.

Test : `tests/test_tableaux_enumerations.py`.

## 31. `vtx pourquoi` : d'où vient ce que le programme montre (0.942)

`vtx pourquoi PROG` joue le programme, puis remonte chaque valeur montrée de ligne en ligne. `exemples128/remise.vtx` :

```
ligne 20 : afficher("à payer :", du)   montre « à payer : 95 »
    du = 95   ← ligne 19 : soit du = remise(total, 100)
        95   ← ligne 6 : retour montant - montant / 10   (car ligne 5 : si montant > seuil, seuil = 100, montant = 105)
            montant = 105   ← ligne 19 : soit du = remise(total, 100)
                total = 105   ← ligne 17 : total = total + a.prix * a.nombre
                    …
```

- `vtx pourquoi PROG total` : la dernière valeur de la variable `total` ; `vtx pourquoi PROG remise.montant` : celle de cette
  fonction. Les nombres qui suivent sont les entrées du programme ; un mot : `vtx pourquoi PROG "" oser`.
- Sont suivis : les variables, les paramètres, les résultats, les champs, les cases d'un tableau (même trié), les dictionnaires, les
  fonctions données à une autre, les modules (« outils.vtx, ligne 2 »). « (car ligne 5 : si …) » : la condition qui a laissé passer la
  ligne, avec ce que valaient ses variables ; « (tour i = 2) » : le tour d'un `pour`.
- Une boucle qui s'ajoute à elle-même se résume (« … la même ligne, encore 139 fois … »), jusqu'à son début.
- Un programme arrêté par une erreur : la ligne où il s'arrête, et d'où vient la valeur en cause.
- Un programme à réactions : ses liaisons, comme avant (0.940) ; une variable d'une fonction, comme ci-dessus.
- **Comment** : rien n'est ajouté au programme. La machine des mots, écrite en vtx, porte une ombre : pour chaque registre et chaque mot
  de la mémoire, le numéro de l'événement qui a fait sa valeur. Elle joue environ deux millions d'instructions par seconde, et garde les
  huit derniers millions d'événements : au-delà, le plus ancien est oublié.
- **Ce qu'il ne dit pas** : ce qui n'a pas eu lieu (la ligne qu'une condition a fait sauter).

Test : `tests/test_pourquoi_tout.py`.

## 32. `vtx refaire`, l'heure d'ici, un zéro puis un texte (0.942)

- **`vtx refaire abime.adn`** : les témoins d'un ADN réparent ce qui est abîmé par endroits ; au-delà, il est « variable » et ne se lance
  pas. Il garde pourtant son texte, et le sceau de ce texte : si le sceau est vrai, le texte est recompilé et l'ADN rangé à neuf dans
  `abime-refait.adn` (le même, octet pour octet, que l'ADN d'origine), avec le texte à côté, `abime-refait.vtx`. L'ancien brin n'est pas
  touché : c'est la preuve. Un texte touché aussi : rien n'est refait.
- **`heure_locale()`** : `maintenant()` à l'heure d'ici, pour les fonctions `date_…` ; `decalage_local()` : l'écart, en secondes, l'heure
  d'été comprise. Sous Windows, le système le tient à jour ; ailleurs, vtx lit le fuseau (la variable `TZ`, sinon `/etc/localtime`).
  Toutes les machines le savent (0.943 : la machine des mots aussi, sous Windows).
- **`soit s = 0;` puis `s = "abc";`** : `s` est un texte, pas encore posé (`nul`), si tout ce qu'il reçoit est 0, `nul` ou un texte.
  Avant, il se montrait comme un nombre (son adresse), et `s == "abc"` comparait des adresses. Un type écrit garde le dernier mot.
- **La machine Rust** (`lugus.exe`) dit, sous une erreur, dans quelle fonction elle s'est arrêtée.

Test : `tests/test_refaire_heure.py`.

## 33. Écrire comme en Rust (0.943)

`exemples128/village.vtx` les montre ensemble. Tout ceci se réécrit dans le langage d'avant : aucune machine n'a changé, un programme
qui n'en use pas garde ses mots.

**Affecter**

```
x += 1;   t[i] *= 2;   p.force -= 0.5;          // += -= *= /= %= &= |= ^= <<= >>= ; t[f()] += 1 n'appelle f qu'une fois
soit (q, r) = diviser(17, 5);                   // plusieurs valeurs d'un coup
(a, b) = (b, a);                                // un échange ; « _ » pour ce que l'on ne garde pas
soit Point { x, y: hauteur } = p;               // les champs d'une structure
```

**Une valeur qui se choisit** : `si`, `selon` et un bloc rendent leur dernière expression, partout où l'on attend une valeur.

```
soit prix = si age < 12 { 5 } sinon { 9 };
soit mot = selon n { 0 { "rien" } 1..=3 { "peu" } autre { "beaucoup" } };
soit k = { soit a = 2; a * a };
soit bit = si n & 1 == 1 { "1" } sinon { "0" } + suite;        // et la valeur continue
```

**Les boucles**

```
pour i dans 1..=5 { … }                         // 5 compris
pour i dans 0..n par -1 { … }                   // les mêmes valeurs, à rebours ; aussi un tableau, un texte
dehors: pour a dans t { pour b dans u { si a == b { arreter dehors; } } }     // et « continuer dehors; »
pour o dans Outil { … }                         // chaque valeur d'une énumération
```

**`selon`** : un texte, un intervalle (`1..5`, `1..=5`), une condition en plus (`7 si x > 3 { … }`, `_ si … { … }`).

**Les fonctions**

```
fonction naitre(nom, age = 20, force = 1.0) { … }          // des valeurs par défaut
naitre("Epona", force: 3.5)                                 // un argument par son nom
fonction bornes(t): (entier, entier) { … retour (petit, grand); }
trouver_nom(gens, "César") sinon personne                   // un résultat `T?` : la valeur, ou celle-ci (0.950 : toute valeur, section 39)
```

**Les textes**

```
f"{nom} a {age} ans, force {force:.2}"          // {n:5} {n:<5} {n:^5} {n:05} ; {{ et }} pour les accolades
"\u{e9}"                                         // un caractère par son numéro ; un texte peut tenir sur plusieurs lignes
afficher();                                      // une ligne vide ; ecrire(a, b, c) : comme afficher, sans aller à la ligne
```

**Les morceaux** : `t[a..b]`, `t[..b]`, `t[a..]`, `t[a..=b]`, d'un tableau ou d'un texte (une copie). `[0; 10]` : dix zéros.

**Les structures** : `Point { x, y }` (le nom suffit), `Point { x: 5, ..p }` (le reste comme `p`).

**Et aussi** : `type Age = entier;`, `constante K = 3;` dans une fonction, `/* … */` les uns dans les autres.

Refusé, avec la ligne et la raison : une cible qui est un appel (`f().x += 1` jouerait `f` deux fois) ; `3..0 par -1` (les bornes
s'écrivent à l'endroit) ; un argument nommé qui n'existe pas, ou donné deux fois ; un uplet qui n'a pas le bon nombre de noms.

Test : `tests/test_ecriture.py`.

## 34. Les types que l'on n'écrit pas (0.943)

Avant, un paramètre sans type était un entier, et `filtrer(textes, …)` rendait des nombres : le programme se trompait sans le dire. vtx
**devine** maintenant : il lit tout le programme, et donne à chaque nom sans type celui de ce qu'il reçoit.

```
fonction plus_grand(a, b) { retour si a > b { a } sinon { b }; }
afficher(plus_grand(3, 7), plus_grand(2.5, 0.5), plus_grand("chêne", "gui"));      // 7 2.5 gui
```

- **D'où il le tire** : le résultat d'une fonction, de ses `retour` ; un paramètre, de tous ses appels ; un champ, de tout ce qu'on y
  range ; un tableau neuf (`[]`), de ce qu'on y ajoute ; la fonction donnée à `transformer`, `filtrer`, `trier_par`…, du tableau.
- **`[]` va avec n'importe quel tableau** : `retour [];` dans une branche et `retour noms;` dans l'autre, `f([])`, `soit w = [];` puis
  `w = ["a"];`. Une fonction qui s'appelle elle-même (un tri, un arbre, des permutations) suit ses autres `retour`.
- **Une version par type** : `plus_grand` appelée avec des nombres, des flottants et des textes devient trois fonctions, chacune juste
  et aussi rapide que si elle avait été écrite pour son type.
- **Un type écrit garde le dernier mot.** Rien n'est deviné sur ce qui est écrit.
- **Ce qui se contredit est refusé**, à la ligne : une variable, un tableau, un dictionnaire, un champ qui reçoit un texte puis un nombre
  (« « n » reçoit un nombre (ligne 4), puis un texte : une seule sorte de valeurs ») ; une fonction qui rend tantôt l'un, tantôt l'autre ;
  une fonction donnée qui n'a pas le bon nombre de paramètres.
- **Chaque valeur à sa place**, comme en Rust. Avant, vtx montrait une adresse, ou zéro, ou s'arrêtait en route. Il refuse maintenant :

| On écrit | vtx dit |
|---|---|
| `noms = ["un"]; ajouter(noms, 2);` | un texte[] ne range pas un entier (texte(n) écrit un nombre en texte) |
| `majuscules(3)`, `longueur(3)`, `sinus("4")` | « majuscules » attend un texte : il ne reçoit pas un nombre… |
| `contient("abc", "b")` | « contient » attend un tableau : il ne reçoit pas un texte (contient_texte cherche dans un texte) |
| `S { nom: ["a"] }` (`nom: texte`) | le champ « nom » de S est un texte : il ne reçoit pas un texte[] |
| `ranger(dico(), 3, "a")` | une clé de ce dictionnaire est un texte : elle n'est pas un nombre (dico_nombres() a des nombres pour clés) |
| `"a" - 1`, `[1] + [2]`, `"a" == ["a"]` | « - » ne s'applique pas à un texte… |
| `si "a" { … }` | une condition n'est pas un texte (comparez-le : t != nul, longueur(t) > 0) |
| `t["a"]` | une case se désigne par un nombre : pas par un texte |
| `[1] == [1]` | « == » ne compare pas encore deux tableaux, case par case… |

  Un champ écrit `: entier` prend aussi l'adresse d'un texte : c'est la façon, voulue, d'y ranger tantôt l'un, tantôt l'autre.
- **`vrai` et `faux` donnés ou rendus sans type restent 1 et 0** : un `si` les lit. `: logique` les garde comme logiques (« vrai »,
  « faux »).
- **Quand il ne sait pas**, il ne devine pas : un mot lu directement dans le cube (`@2[5]`) peut être un nombre ou une adresse. Une
  fonction qui en reçoit un garde une seule version ; écrivez alors les types.
- **Mots nouveaux** : `trier_avec(t, avant)` (la fonction dit si `a` passe avant `b`), `valeurs(d)`, `decimales(x, n)`.
- **Les dictionnaires ont un type** : `dico[texte]`, `dico_nombres[flottant]` ; ils se montrent `{"a": 1}`.
- **Un texte se parcourt** : `pour c dans texte`, `s[i]` donnent le numéro du caractère, comme `car` ; `car_texte(c)` en refait un
  texte. `"a" < "b"` compare dans l'ordre des caractères.

*(0.944 : la suite de ce tableau n'est plus prévue sous sa forme de Rust : voir la section 36.)*

**Face à Rust.** Soixante-six façons d'écrire de Rust ont été essayées (dossier `tests/ecriture` pour celles qui passent) : un quart
passait avant, les deux tiers maintenant (quelques-unes sous une autre forme : `dico[texte]` pour `dico<texte>`). Ce qui manque encore :

| Il manque | Rust | Prévu |
|---|---|---|
| une énumération dont les valeurs portent des données | `enum Forme { Rond(f64), … }` | 0.944 |
| un uplet rangé dans un tableau ou donné à une fonction : `[(0, 1), (2, 3)]`, `pour (x, y) dans t` | `Vec<(i32, i32)>` | 0.944 |
| les méthodes, `p.norme()` | `impl` | 0.944 |
| une structure pour tous les types | `struct Pile<T>` | 0.944 |
| les interfaces | `trait` | 0.944 |
| `?` qui rend l'absence à qui appelle | `?` | 0.944 |
| les opérateurs, l'égalité et la copie d'une structure, l'égalité de deux tableaux | `Add`, `PartialEq`, `Clone` | 0.944 |
| les ensembles, les files, le JSON, les entiers de 8 et 16 bits | `HashSet`, `VecDeque`, `serde`, `u8` | 0.945 |
| les fils et les canaux | `thread`, `mpsc` | 0.945 |
| les avertissements (variable inutile, code jamais joué) | `rustc` | 0.945 |

Test : `tests/test_ecriture.py`, `tests/test_places.py` (110 valeurs, à leur place ou non).

## 35. La grammaire de vtx (0.944)

*Le pourquoi : `docs/vtx-grammaire.md`.*

Une grammaire est à soi quand elle pose sa propre question. Celle de vtx : **que sait-on, qui l'a dit, et que fait-on quand on ne sait
pas ?** Quatre phrases y répondent. L'écriture d'avant marche toujours, et les deux se mêlent dans un même programme.

```
fonction ordre(vue: logique, ouie: logique): texte :
    attaque est vue  d'après "le guetteur du nord"
    attaque est ouie d'après "le guetteur du sud"
    rend attaque ?
        vrai     : "aux remparts"
        faux     : "on dort"
        inconnu  : "on envoie un éclaireur"
        variable : "on réunit le conseil"

ordre(vrai, faux) -> majuscules -> afficher          // ON RÉUNIT LE CONSEIL
```

### Dire : `est`

- `x est E` : dit x, une fois (`soit x = E;`). `x: texte[] est []` : avec son type. `x est vrai` fait un logique.
- Une seconde fois, c'est une faute : « x est déjà dit (ligne 1) ; pour le changer : « x devient … » ».
- **`x est E d'après S`** : un témoignage. x est un logique ; chaque témoignage s'ajoute aux autres (`fusion`) sans en effacer aucun : deux
  témoins contraires donnent `variable`. S est un texte ou n'importe quelle valeur (`d'après g.nom`). E est un logique, ou une comparaison
  (`d est distance < 20 d'après "la mesure"`). x vit dans le plus petit bloc qui contient tout ce qu'on en dit : dit dans une boucle et
  demandé après elle, il garde tous les tours.
- **`pourquoi x`** montre x et chacun de ses témoins, avec sa ligne :
  ```
  attaque est variable
      le guetteur du nord, ligne 2 : vrai
      le guetteur du sud, ligne 3 : faux
  ```
- Dans une condition, `est` compare : `si nom est "Ana"`, `si o.outil n'est pas Outil.lime`.

### Changer : `devient`

`x devient E`, `p.age devient 4`, `t[i] devient 3`, `(a, b) devient (b, a)`. Un nom jamais dit est refusé. Sur un fait qui a des témoins :
il repart de cette ligne-là.

### Transformer : `->`

- `E -> f -> g(2)` vaut `g(f(E), 2)`. En début de phrase, plusieurs valeurs : `2, 3 -> plus -> afficher`.
- `E -> x`, en fin de phrase, avec un nom neuf : `x est E`. Le nom doit être relu plus loin (`-> affichr` n'est pas pris pour une variable).
  Si le langage a une fonction de ce nom (`reste`, `bas`…), c'est elle qui est appelée : écrivez alors `reste est E`.
- La flèche prend tout ce qui est à sa gauche ; une comparaison se met entre parenthèses : `(a > 2) -> afficher`.
- Une flèche par ligne si l'on veut : une ligne qui commence par `->` continue la précédente.

### Demander : `?`

- `E ?`, puis une réponse par ligne, en retrait ; ou `E ? { réponse : phrase }`, sur une ligne. Rendue ou rangée, chaque réponse est une valeur : `m est n ? { 0 : "rien", autre : "un" }`.
- **Sur un logique**, les quatre réponses, ou `autre` : « la question ne dit rien de : variable ».
- **Sur une comparaison** (ou un mot qui répond par oui ou par non : `contient_texte`, `est_vide`…, une fonction dont tous les résultats
  comparent), `vrai` et `faux`.
- **Sur un nombre, un texte** : leurs valeurs, des intervalles, une garde (`1..=3 si x > 2 : …`), et `autre`.
- **Sur une énumération** : toutes ses valeurs et `inconnu`, ou `autre`.
- Un nombre là où l'on demande vrai ou faux est refusé (avec `selon`, 0 y valait vrai : un piège).

### Le retrait fait le bloc

- **Une ligne qui finit par `:`** (après `si`, `sinon`, `pour`, `tantque`, `répéter`, `supposons`, `retenir … alors`, `fonction`,
  `structure`, `enumeration`, une réponse) **ou par `?`** ouvre un bloc : toutes les lignes en retrait qui la suivent.
  ```
  pour h dans gens :
      si h.age > 60 :
          afficher "Respect,", h.nom
      sinon :
          afficher "Salut", h.nom
          h.age devient h.age + 1
  afficher "fini"
  ```
  Le `:` peut manquer (`si x > 3`, puis des lignes en retrait) ; `alors` le remplace.
- Les lignes d'un bloc commencent à la même colonne ; une tabulation va au multiple de 4 suivant.
- **Rien n'est deviné** : une ligne en retrait sous une phrase déjà finie, un retrait qui ne tombe sous aucun bloc, un `:` que rien ne suit
  sont refusés, à la ligne.
- Les accolades marchent toujours, et les deux se mêlent : `si a { b }` sur une ligne, un bloc en retrait dans des accolades. Entre des
  parenthèses ou des crochets, une fonction sans nom garde ses accolades, ou `rend`. Une réaction garde les siennes.
- Dans Ogmios, Entrée après `:` ou `?` avance d'un cran ; Retour arrière, dans la marge, recule d'un cran.

### Les tournures

| On écrit | C'est |
|---|---|
| `pour i de 1 à 5 :` | `pour i dans 1..=5` ; `de 10 à 0` compte à rebours, `par 2` saute |
| `répéter 3 fois :` | une boucle sans nom |
| `tant que x > 0 :` | `tantque` |
| `si x > 3 alors afficher "a" sinon afficher "b"` | `si x > 3 : …, sinon : …` |
| `fonction salut :`, puis `salut` | sans parenthèses quand il n'y a rien à donner |
| `nom est demander("Ton nom ? ")` | la question posée, la réponse lue ; `nombre(demander(…)) sinon 0` pour un nombre |

`si x = 5` et `19,90` sont refusés avec ce qu'il faut écrire (`x est 5`, `19.90`). Un mot seul qui n'est pas une fonction aussi. Une fonction
qui voudrait changer un nom dit hors d'elle : la faute dit de le lui donner, et de rendre la nouvelle valeur.

### Écrire léger

- **La fin de la ligne finit la phrase** : pas de `;`. Une ligne qui commence par un signe (`+`, `->`, `.`, `,`) ou par `sinon` continue la
  précédente ; une ligne qui commence par `(`, `[` ou `@` en ouvre une neuve.
- **Une seule phrase** après `si`, `sinon`, `pour`, `tantque`, `supposons` : sur la même ligne, après les deux-points. `si x > 3 : afficher "a"`,
  `pour i dans 0..3 : ajouter(t, i)`, `m est si c : 1, sinon : 2`.
- **`rend E`** (`retour`). Une fonction d'une valeur : `fonction double(x) rend x * 2`, et sans nom : `filtrer(t, fonction(x) rend x > 1)`.
- **Un ordre sans parenthèses** : `afficher "total :", n`.
- **Une valeur par ligne** dans une liste, une structure écrite, une structure déclarée : sans virgule.
- **Pas de `principal`** : les phrases hors de toute fonction en font un, dans leur ordre. Importé, le fichier ne les joue pas.
- **Les majuscules ne comptent pas** : `Afficher`, `NOM`, `nom`. Le nom garde l'écriture de sa déclaration ; dans `v.Nom` et
  `Village { Nom: … }`, c'est le champ. Un nom de la fonction passe avant un mot du langage. Deux noms qui ne diffèrent que par là (`PENTE`
  et `pente`) restent possibles s'ils sont écrits exactement ; une troisième écriture est refusée, avec les deux. Les textes entre
  guillemets ne changent pas.
- **Les accents** : un mot inconnu de trois lettres ou plus est lu sans eux, si un seul lui ressemble (`réaction`, `decision`).

Un programme d'avant garde exactement ses mots : `H` et `h` y sont deux noms, comme toujours.

### `vtx corriger`

Un mot que personne ne connaît est dit, avec le plus proche. Proche au sens de la main : une lettre oubliée, doublée, deux lettres
échangées, la touche d'à côté sur un clavier français, un accent, un son (`f` et `ph`, `é` et `ai`) coûtent moins qu'une lettre au hasard.
Sur 1 600 fautes tirées au hasard dans nos programmes, 98 sur 100 retrouvées, contre 87 avec la règle d'avant (des fautes simulées : les
vôtres diront le reste).

- `vtx corriger PROG.vtx` : relit tout le programme, dit chaque correction ; l'original reste dans `PROG.vtx.avant`. Les mots qui font le
  plan d'abord (`fonctyon`), les autres ensuite : un nom du programme passe avant un mot du langage, et la place compte (un type après
  `x:`, `dans` après `pour x`, un champ après un point). Un mot écrit une seule fois, là où il est déclaré, et plusieurs fois autrement
  ensuite : c'est la déclaration qui est fautive.
- `vtx corriger PROG.vtx --annuler` : comme avant.
- `vtx corriger PROG.vtx --sauf danger` : pas celui-là ; le Druide s'en souvient (`nemeton/druide.frappe` : une preuve pour, une preuve
  contre). Une correction ne devient une preuve que si le programme compile ensuite.
- Un programme qui compile n'est pas touché : deux noms qui se ressemblent trop y sont seulement montrés.

**0.945 : les signes.** Un guillemet, une parenthèse ou un crochet oublié : la faute dit la ligne où il s'ouvre, et `corriger` essaie de
gauche à droite les places où il peut se fermer (avant une virgule, un `+`, un `:`, la fin de la ligne…) ; il garde la première que le
compilateur accepte, et montre la ligne telle qu'elle devient : `ligne 2 : « " » ajouté : afficher "à payer :", du`. Sur 167 signes
ôtés au hasard dans les dix programmes, 162 remis à leur place. **À relire** :
`afficher(a, b` peut vouloir dire deux choses, le compilateur n'en voit qu'une. Une fonction sans paramètre que rien n'appelle : l'appel est
ajouté à la fin.

Essayé sur les dix programmes de `exemples128/phrases`, une à trois fautes au hasard dans chacun : 253 programmes sur 260 réparés d'un seul
coup, à la sortie près. Le reste : un nom dit une fois et relu une fois (rien ne dit lequel des deux est le bon), un paramètre mal écrit.

Le compilateur, lui, ne devine jamais : il propose, et s'arrête.

### Plus doux (0.945)

- `« Bonjour »` et `“Bonjour”` sont des textes, comme `"Bonjour"` ; les blancs au bord des « » ne comptent pas.
- Un `;` de trop (`;afficher 1`, `afficher 1;;`) ne dit rien ; `afficher "a";` est permis.
- Un programme fait de fonctions que rien n'appelle : « il n'y a rien à lancer : « salut » est écrite, mais aucune phrase ne l'appelle
  (écrivez « salut() » après elle, sans retrait) », à la ligne de la fonction ; un programme vide le dit aussi.
- En code machine, **ce qui s'écrit paraît à mesure** : la question de `demander` avant la réponse, une ligne dès qu'elle est finie, ce qui
  est écrit avant un `dormir`. Et le texte n'a plus de limite (il s'arrêtait à 16 Mo). Un programme qui emploie `sortie` garde son ordre :
  les sorties d'abord, le texte à la fin, ou avant une question ou un `dormir`.
- `vtx souffler REPONSES FIN` : pour Ogmios, il porte à un programme les réponses tapées dans la fenêtre.

### Trois refus de plus

En essayant tout cela, trois erreurs passaient sans rien dire, même en 0.943 :

- **la case d'une fonction** : `reste[0]`, `pour x dans reste`, `longueur(reste)`, quand la variable s'appelait `rete` : `reste` est une
  fonction du langage, et la machine lisait à côté. Refusé, avec la ligne ;
- **la valeur d'une fonction qui ne rend rien** : `n est dire(4)` donnait 0. Refusé ; `3 -> dire` et `rend dire(x)` restent permis ;
- **un champ inconnu à qui l'on donne une fonction** (`o.faires devient double`) arrêtait le compilateur. Il le nomme.

### Vérifié

`tests/test_phrases.py`. 322 programmes du dépôt ont été réécrits par une machine dans cette grammaire, leurs blocs en retrait
(`tests/moderne.py`) : 319 donnent exactement les mêmes mots ; les trois autres le devaient (deux modules promis par leur empreinte, un
`x est vrai` devenu logique). Dix ont été réécrits à la main (`exemples128/phrases`) : la même sortie. Des centaines de programmes abîmés au
hasard, leurs marges aussi : toujours le même verdict des deux compilateurs.

**Ce qui n'y est pas** : les réactions gardent leur forme. `est` avec témoins ne porte que sur un logique. Une variable ne devrait plus
s'appeler `est`.

## 36. Ce qui manque, à la façon de vtx

| Besoin | Rust | vtx | Prévu |
|---|---|---|---|
| plusieurs types acceptés | `trait`, `impl` | l'affinité : `fonction tracer(x avec surface, nom)` prend tout ce qui a une surface et un nom | après l'optimisation |
| une valeur de plusieurs formes | `enum` à données | `forme Figure { cercle(rayon) ; rectangle(l, h) }`, lue par `?` | après l'optimisation |
| une erreur qui remonte | `?` | le doute traverse la flèche ; on le traite au bout | **0.950** (section 39) |
| `p.norme()` | `impl` | `p -> norme` | **0.944** |
| l'égalité et la copie d'une structure, de deux tableaux, les opérateurs, un uplet dans un tableau | `derive`, `impl Add` | les mêmes, simplement | après l'optimisation |
| ensembles, files, JSON, entiers de 8 et 16 bits, avertissements | | | après l'optimisation |
| des fils et des canaux | `spawn`, `channel` | les réactions : ce qui n'est pas lié se fait ensemble | à mesurer |

## 37. La largeur d'un nombre à virgule (0.947)

Un tableau de flottants a la largeur que l'on écrit : `flottant[]` (128 bits), `flottant_64[]` ; de même `flottant_64[][]`,
un champ, un paramètre, un résultat, `dico[flottant_64]`. Avec `dunon;`, `flottant[]` et `flottant_64[]` sont le même tableau.

```
soit t: flottant_64[] = [1.5, 2.5, 0.1];
ajouter(t, 0.3);  t[0] += 1;                 // le nombre écrit prend la largeur du tableau
afficher(somme(t), t[2] * 2.0);              // en flottant_64
```

**Un nombre écrit sans lettre n'a pas de largeur à lui : il prend celle de sa place.** Avant, `soit y: flottant_64 = 1.5;` était refusé, et
`y * 0.5` passait en 128 bits, donc lentement.

| On écrit | 0.5 vaut |
|---|---|
| `soit y: flottant_64 = 0.5;` `p.x = 0.5;` `f(0.5)` `t[i] = 0.5` | la largeur de `y`, du champ, du paramètre, du tableau |
| `x * 0.5`, `max(x, 0.5)`, `si x < 0.5` | la largeur de `x` |
| `soit s = 0.0;` puis `s = s + x;` | la largeur de ce que la fonction met dans `s` |
| `soit t = [0.0; n];` puis `t[i] = x;` | la largeur de ce que la fonction range dans `t` |
| rien autour ne la dit | 128 bits, comme avant |
| `0.5D`, `0.5Q` | 64, 128 bits, toujours |

- **Un flottant plus large ne se coupe pas sans qu'on l'écrive** : `t[1] = sinus(2.5)` dans un `flottant_64[]` est refusé, et le message
  donne la conversion : `flottant_64(…)`. Un entier, lui, devient un flottant.
- **Un tableau à une place fixe** a aussi sa largeur : `tableau v[1000] de flottant_64 @2[0];` (ou `flottant`). Il ne peut pas
  être `cumulant` : l'ordre des additions change le résultat, et vtx ne le cache pas.
- **`abs(x) < 0.1`, `abs(x) / 2.0`, `max(abs(x), y)`** vont avec des flottants (avant, refusés : `abs` passait pour un entier relatif).
- **Une fonction qui en contient une sans nom n'a qu'une version** : appelée avec un `texte[]` puis un `entier[]`, elle est refusée.

**Ce qui se trompait sans le dire, et ne le fait plus.** Dans `principal`, `tableau t[3];` est posé hors du tas (0.913) : ses cases y
perdaient leur type (un flottant montré comme un grand entier, un texte comme une adresse), et un indice trop grand lisait à côté. Les
cases gardent leur type, l'indice est vérifié, et seul un tableau de nombres se pose. Un tableau neuf qui se remplit de lui-même
(`t[1] = t[0] * t[0]`) restait un tableau d'entiers : ce qui se calcule de lui n'en dit plus rien, les autres valeurs décident.

**En code machine.** Le tas (seize millions de mots) est d'un seul tenant, à une place connue : `t[i]` se lit et s'écrit sur place, vérifié,
sans appel et sans chercher sa page. Une case ou un champ `flottant_64` entre dans un calcul comme une variable. Un tableau posé, ou à une
place fixe des étages 1 et 2, est serré (8 octets pour un `flottant_64`), même si le programme écrit des textes.

Test : `tests/ecriture` (`flottants_*`, `biblio_f64`, `poses`, `neufs_eux_memes`, `absolu`, `boucles_flottantes`, `refus_*`).

## 38. Un entier compte son signe (0.949)

Avant la 0.949, un entier s'affichait avec son signe et se comparait sans lui : `soit n = -1; si n < 5` répondait « non », `-7 / 2` donnait un
nombre immense, `tantque i >= 0` ne finissait jamais. Rien ne le disait. Un nombre qui s'affiche -1 est maintenant plus petit que 5 :

```
soit n = -1;
afficher(n < 5, min(n, 3), -7 / 2, -7 % 3);      // 1 -1 -3 -1 : la division coupe vers zéro, le reste a le signe du premier
pour i dans 0..n { … }                           // aucun tour (avant : 2^128)
pour i dans -3..3 { … }                          // de -3 à 2
constante FROID = -7 / 2;                        // -3 : les constantes aussi
```

Sont concernés `<`, `<=`, `>`, `>=`, `/`, `%`, `min`, `max`, les bornes d'un `pour`, et `min … pour chaque`, `max … pour chaque` dans une
réaction. Ce qui ne change pas :

- `>>` glisse les bits d'un entier, comme `<<` : pour diviser, `/ 2` ; pour glisser en gardant le signe, `.>>` ;
- `entier_64` sur Lugus, `entier_128`, les flottants gardent leurs règles ; les opérateurs pointés (`.<`, `./`…) comptent toujours le signe ;
- un indice négatif est hors du tableau, et le programme s'arrête en le disant.

Quand le compilateur sait que les deux côtés ne sont jamais négatifs (`longueur(t)`, un compteur qui monte de zéro, `x & 255`), il écrit les
mêmes mots qu'avant : compter le signe ne coûte alors rien.

**`hex;`** au début d'un fichier, avant ses fonctions : les entiers de ce fichier sont des mots du cube (couleurs, adresses, empreintes), et un
mot n'a pas de signe. `<`, `/`, `%` et les autres y prennent tout le mot, comme avant la 0.949 :

```
hex;
fonction plus_clair(a, b) { retour a > b; }      // #FF000000… est plus grand que #00FF0000…
```

La directive ne vaut que pour son fichier : un programme peut compter avec le signe et importer un module écrit avec `hex;`. Les modules qui
travaillent sur des mots (le compilateur, Lugus en vtx, Gobannos, le lecteur d'ADN, le Druide) la portent. Un `relatif` y garde son signe.

**Un programme d'avant.** Deux habitudes changent de sens. Une réponse absente se cherchait parfois comme un nombre immense : `position(t, " ")`
rend -1, à demander par `k < 0` (et non `k > 1000`). Une borne se vérifiait parfois d'un seul côté : `si x < largeur` écartait aussi les x
négatifs ; il faut écrire `si x >= 0 && x < largeur`. Les grandes applications qui comptent ainsi (Ogmios, le Gobatix d'avant, Belenos, le jeu)
portent `hex;` : rien n'y change jusqu'à leur refonte.

**Une directive seule sur sa ligne** (`hex`, `dunon`, `tracer`, `taranis`) n'a pas besoin de `;` : la fin de la ligne finit la phrase
(section 35).

Tests : `tests/ecriture/signe.vtx`, `signe_dunon.vtx`, `signe_hex.vtx`.

## 39. Ce qui manque se demande : les erreurs en quatre valeurs (0.950)

Une case, un diviseur, un fichier, un nombre lu dans un texte peuvent manquer. Beaucoup de langages n'ont qu'un mot pour cela (`null`, une
exception). vtx a les quatre valeurs de sa logique, et dit laquelle :

| État | Ce qu'il veut dire | Exemples |
|---|---|---|
| **vrai** | la valeur est là | `t[1]` d'un tableau de trois cases |
| **faux** | on sait qu'il n'y en a pas | `t[8]`, `10 / 0`, `nombre("abc")`, `premier([])`, une clé absente d'un `dico()` |
| **inconnu** | personne n'a rien dit | `nombre("")`, un fichier absent, `nul`, une clé absente d'un `dico_ouvert()`, un flottant jamais calculé |
| **variable** | deux réponses contraires | `0.0 / 0.0`, `racine(-1.0)`, une clé affirmée puis niée |

**Trois façons de demander**, sur n'importe quelle expression :

```
soit note = notes[place] sinon 0;                  // la valeur, ou celle-ci
notes[place] ? {                                   // les quatre réponses, exigées (ou « autre »)
    vrai(n)  : afficher(n);
    faux     : afficher("pas de note à cette place");
    inconnu  : afficher("on ne sait pas");
    variable : afficher("deux notes contraires");
}
selon total / combien { vrai(m) { … } autre { … } }
```

**Le doute traverse le calcul.** Une seule question suffit pour toute l'expression, si longue soit-elle ; le premier doute rencontré est la
réponse. Ce qui dépend d'une valeur qui manque ne se joue pas :

```
soit age = "12 ans" -> nombre -> double sinon 0;   // « 12 ans » n'est pas un nombre : double ne se joue pas, age vaut 0
soit m = (a[i] + b[j]) / n sinon 0;                // une case, l'autre, ou un diviseur nul
afficher(p.suite.nom sinon "personne");            // un maillon nul de la chaîne : inconnu
```

L'autre valeur, elle, ne se calcule que si elle sert : `nombre(ligne) sinon demander_encore()` ne redemande que s'il le faut.

**Sans question, vtx ne ment pas.** La machine s'arrête et dit la ligne, au lieu de donner une valeur fausse. Avant la 0.950, `5 / 0` valait -1,
`7 % 0` valait 7, `nombre("abc")` et `premier([])` valaient 0, sans un mot :

```
erreur : ligne 4 : une division par zéro ; la machine s'arrête plutôt que de donner un nombre faux (« a / b sinon v » dit quoi prendre alors)
```

| On écrit | Sans question | Demandé |
|---|---|---|
| `t[i]`, `t[i][j]`, `s[i]` (un texte), un tableau posé | arrêt (un tableau posé `@étage[…]` : rien n'est vérifié) | faux |
| `a / b`, `a % b` d'entiers, `b` nul | arrêt | faux |
| `nombre(t)` | arrêt si t n'est pas un nombre, ou s'il est vide | faux ; inconnu s'il est vide |
| `premier`, `dernier`, `retirer`, `piocher`, `maximum`, `minimum` d'un tableau vide | arrêt | faux |
| `p.nom`, `p` nul | arrêt | inconnu |
| `trouver(d, c)` | 0 (ce qui sert à compter : `trouver(d, c) + 1`) | faux, inconnu ou variable, comme `savoir` |
| `trouver_si(t, f)` | 0 | faux |
| `position(t, u)`, `indice(t, x)`, `rang_si`… | -1 | faux |
| `lire_fichier(f)`, `argument(k)`, `lire_ligne()` | un texte vide | inconnu ; faux ; inconnu à la fin de l'entrée |
| un flottant (`0.0 / 0.0`, `lire_flottant("")`) | le flottant porte son état | son état (`etat(x)`) |
| une fonction `: T?` | la valeur, et son état à part | son état |

`E sinon v` est refusé quand rien ne peut manquer dans `E` (`2 + 3 sinon 0`) : la question n'aurait pas de sens, et vtx le dit. Les deux
côtés sont de la même sorte : `notes[7] sinon "rien"` est refusé (un texte à la place d'un nombre), `notes[7] sinon 2.5` donne un flottant. Dans un fichier
écrit avec `hex;` (section 38), une division par zéro garde l'ancien résultat. Sur la carte graphique, un diviseur nul lève un drapeau : la
boucle revient au processeur, qui s'arrête et dit la ligne. Dans une réaction, les erreurs passent par les liaisons (`reparer`, `docs/vtx-reactions.md`).

`nombre` accepte maintenant les blancs autour et le `+`, comme `nombre_su`. Une division dont le diviseur n'est pas un nombre écrit regarde
d'abord s'il est nul : sans prix mesurable (trois millions de `pgcd(i, j)` : 201 ms avant, 202 après).

Tests : `tests/test_manques.py`, `tests/ecriture/manques.vtx`, `tests/phrases/manques.vtx`.

## 40. La vitesse : l'ARN d'un moment, les petits objets, le Hex pour trier (0.951)

Rien à écrire de plus : ces quatre idées travaillent seules, dans le code machine (`vtx PROG.vtx`, `vtx forger`).

**L'ARN d'un moment.** Dans une cellule, l'ADN (T) reste, l'ARN (U) sert puis se défait. Un programme fait pareil : dans un tour de boucle,
beaucoup d'objets, de textes et de tableaux ne servent qu'à ce tour. vtx le voit en compilant : si rien de ce qu'un tour prend dans la
mémoire n'est gardé plus loin, ce tour est de l'ARN, et tout est rendu d'un coup à la fin du tour, sans ramasse-miettes.

```
pour i dans 0..2000000 {
    soit p: Point = Point { x: i, y: i * 2 };      // de l'ARN : il ne sert qu'à ce tour
    total = total + distance(p);
}
pour i dans 0..1000 { ajouter(liste, Point { x: i, y: 0 }); }   // de l'ADN : la liste les garde, rien n'est rendu
```

Un tour garde quelque chose, et n'est donc pas de l'ARN, dès qu'il range une valeur qui n'est pas un nombre dans une variable du dehors, un
champ, une case, un dictionnaire, ou qu'il lit une variable posée au tour d'avant. Dans le doute, rien n'est rendu : le ramasse-miettes s'en
charge, comme avant.

**Les petits objets.** Un champ se lit et s'écrit sur place (deux instructions au lieu d'un appel) ; un objet se prend en haut du tas en
quelques instructions.

**Le Hex pour trier.** `trier` range les nombres par casiers, chiffre hexadécimal après chiffre hexadécimal (deux à la fois : 256 casiers),
au lieu de les comparer deux à deux. Le signe et les nombres à virgule compris ; en dessous de 126 cases (62 pour les nombres à virgule),
l'ancien tri reste plus court. `trier_par` et `trier_avec` comparent toujours.

**Diviser par un nombre écrit** (`n / 10`, `h % 1000003`) : une multiplication et un décalage, trouvés en compilant. Diviser par une variable :
le processeur divise sur 32 ou 64 bits dès que les deux nombres y tiennent.

| Programme | 0.950 | 0.951 | C (gcc -O2) |
|---|---|---|---|
| arbres binaires (Benchmarks Game, profondeur 14) | 173 ms | 20 ms | 35 ms |
| fannkuch (n = 9) | 87 ms | 30 ms | 18 ms |
| trier un million d'entiers | 560 ms | 150 ms | |
| trier 300 000 nombres à virgule (128 bits) | 276 ms | 73 ms | |

**Plusieurs fils et le tas.** Une boucle « en bandes » dont le corps prend dans la mémoire (un objet, un texte, un tableau) se joue
maintenant sur un seul fil : le tas est commun, et deux fils pouvaient recevoir la même place (un résultat faux de temps en temps, depuis la
0.860). Pour garder plusieurs fils, on prépare les tableaux avant la boucle et on n'y range que des nombres.

**Un fichier écrit n'a plus de plafond.** Au-delà de 64 Mo, la suite se perdait sans un mot, et `fermer` disait que tout allait bien. Le tampon
double maintenant quand il est plein ; si la mémoire manque, rien n'est écrit et `fermer` rend -1.

**Un grand tableau de quits compte juste.** En code machine, un tableau de quits ou de logiques de plus de 4096 cases gardait huit bits par mot : les
comptes et les copies étaient faux, sans un mot, depuis la 0.859. Chaque mot est maintenant entier.

Tests : `tests/test_petits_objets.py`.

## 41. Le grand tas (0.952)

Avant la 0.952, tout ce qu'un programme fabriquait (textes, tableaux, objets) devait tenir dans 5,7 millions de mots : `tableau(20000000)`
s'arrêtait sur « mémoire pleine ». Il y en a maintenant un milliard, seize gigaoctets, et rien à écrire :

```
soit image = tableau(100000000);                  // cent millions de cases
pour i dans 0..100000000 { image[i] = i & 255; }
afficher(somme(image));                           // une seconde en tout
```

**L'adresse de vtx est celle du processeur.** Le tas est aux cubes 64 à 127 de l'étage 3. L'adresse d'un mot, écrite en hexadécimal, est sa
place dans la machine, un chiffre plus à gauche : le mot `#40000123` est à l'octet `#400001230`. Une case, un champ, une lettre se lisent donc
sans rien chercher, qu'il y ait mille objets ou cent millions.

**La mémoire ne se prend qu'à mesure.** Au départ, le programme réserve des adresses, pas de la mémoire. Une limite grandit avec ce qui vit :
5,7 millions de mots d'abord ; quand le tas y arrive, le ramasse-miettes passe, puis la limite devient le double de ce qui reste.

**Jamais plus que la moitié de la mémoire de l'ordinateur.** Un programme qui s'emballe (une boucle qui ajoute sans fin) ne prend pas tout : il
s'arrête à la moitié, et dit la ligne (`vtx : mémoire pleine`), comme quand le système n'en a plus. Avec 16 Go, le tas va donc jusqu'à 8 Go ; il
faut 32 Go pour le milliard de mots.

**Le ramasse-miettes va deux fois plus vite** : il est maintenant en code machine (dans la version en vtx, que gardent les autres machines, rien
n'a changé). Le programme *binary-trees* du Benchmarks Game à sa taille officielle (profondeur 21) tient dans le tas et se joue en six à sept
secondes, contre quinze pour un C ordinaire (`malloc` et `free`) sur la même machine.

**Un programme sans ADN n'en paie rien.** Seul un programme qui fixe quelque chose (`fixer`, `marquer_adn`, une fonction `adn`…) regarde le brin
d'un mot avant de l'écrire ; vtx le sait en compilant.

| | 0.951 | 0.952 |
|---|---|---|
| le plus grand tableau | 5,7 millions de cases | un milliard |
| compiler Gobatix | 3,2 s | 2,6 s |

À savoir : les cubes 64 à 127 de l'étage 3 sont au tas (une `region` qui les touche est refusée), les cubes 128 à 159 au compilateur quand il se
compile. L'ancienne place du tas (`@3[8388608..14400000]`) est rendue au programme. Une image faite par `sauver_tas` avant la 0.952 n'est plus lue
(`charger_tas` rend 0, comme pour un fichier absent).

Tests : `tests/test_grand_tas.py`.

## 42. Les nombres à virgule, les cases (0.953)

Rien à écrire de nouveau : les mêmes programmes, les mêmes résultats au dernier quit près, plus vite. (Chez Claude, une machine de deux cœurs.)

| `flottant_64` | 0.952 | 0.953 |
|---|---|---|
| mandelbrot, 4000 × 4000 | 16,8 s | 8,0 s |
| n-body, deux millions de pas | 6,1 s | 2,2 s |
| spectral-norm, 2000 | 7,6 s | 1,8 s |

**Le nombre témoin.** Un `flottant_64` a une mantisse de 26 quits ; le processeur, lui, compte en bits et garde un ou deux bits de trop. Après chaque
opération, il faut donc poser le résultat sur la grille des quits. Avant : une trentaine d'instructions. Maintenant, vtx ajoute au résultat une
puissance de 4, choisie pour que son dernier bit soit le dernier quit du résultat, puis la retire : ce qui dépasse tombe de lui-même, et l'arrondi est
le bon (au plus proche, au pair). Trois instructions pour trouver cette puissance, deux pour l'ajouter et la retirer. Le quaternaire reste entier.

**Une variable à virgule garde son double.** Quand une variable ne sert qu'à des calculs et à des comparaisons, elle reste dans un registre du
processeur ; elle ne reprend sa forme de quits que pour être rangée, écrite ou donnée à une fonction. Un appel dans un calcul (`s + f(x) * y`)
ne casse plus ce chemin.

**La vue d'un tableau.** Dans une boucle où rien ne peut changer la taille d'un tableau (pas d'`ajouter`, pas d'appel qui écrit dans la mémoire),
sa taille et la place de ses cases se lisent une fois, au premier accès. Chaque accès suivant ne compare plus que l'indice : l'erreur « hors du
tableau » reste, à la même ligne.

**Une petite fonction ne coûte plus un appel.** Une fonction d'une ligne (`fonction carre(x) rend x * x`) est recopiée à la place de son appel, quand
ses arguments sont des variables, des nombres ou des calculs que rien ne change. Écrire court et nommer ses calculs ne ralentit rien.

À savoir : le `flottant` ordinaire (128 bits, 56 quits) ne profite pas du nombre témoin, le processeur n'a rien de cette taille. Pour un calcul long où
quinze chiffres suffisent, `flottant_64` (`1.5D`) est cinq à dix fois plus rapide. Un processeur sans FMA (avant 2013) prend l'ancien chemin, plus lent,
au même résultat.

Tests : `tests/test_virgule.py`, `tests/test_vues.py`.

## 43. Le Druide partage le travail (0.954)

Rien à écrire. Une boucle `pour` dont les tours ne se gênent pas se joue sur tous les cœurs du processeur, et rend exactement la même chose :

```
fonction collatz(n) { soit k = 0; tantque n != 1 { si n % 2 == 0 { n = n / 2; } sinon { n = 3 * n + 1; } k += 1; } retour k; }
pour i dans 1..n { t[i] = collatz(i); }            // chaque tour n'écrit que sa case : partagée
pour i dans 0..n { somme += t[i]; }                // une somme d'entiers : partagée
pour i dans 0..n { si t[i] > haut { haut = t[i]; } }   // le plus grand : partagée
pour y dans 0..h { pour x dans 0..l { @image[y * l + x] = couleur(x, y); } }   // une image, ligne par ligne : partagée
```

| Chez Claude (deux cœurs, qui en valent parfois un et demi) | un seul fil (0.953) | 0.954 |
|---|---|---|
| mandelbrot, 4000 × 4000 | 7,7 s | 4,0 à 5,6 s |
| spectral-norm, 2000 | 1,8 s | 0,9 à 1,6 s |
| la suite de Collatz, trois millions de départs | 1,3 s | 0,7 à 0,9 s |

**Qui prouve, qui décide.** vtx prouve, en compilant, que les tours ne se gênent pas : chacun n'écrit que ses cases à lui, ne laisse rien au suivant, ou ne fait
qu'ajouter à une somme d'entiers, garder le plus grand ou le plus petit. S'il a un doute, la boucle reste seule. Le Druide décide, en marche, boucle par boucle :
il joue les premiers tours seul, les mesure, et n'appelle les autres cœurs que si ce qui reste en vaut la peine (un tiers de milliseconde) ; puis il regarde s'il
y a gagné. Ce qu'il sait de chaque boucle est une des quatre valeurs : **inconnu** (pas encore mesurée), **vrai** (l'équipe gagne), **faux** (seule, elle va aussi
vite), **variable** (les deux se sont vus : il remesure).

**`vtx druide PROG.vtx`** forge le programme et dit chaque boucle, partagée ou non, et pourquoi, puis les conseils du Druide :

```
    ligne 6 : partagée entre les cœurs, quand elle en vaut la peine
    ligne 9 : seule : deux tours pourraient toucher la même case de t
    ligne 12 : seule : f est une somme à virgule : l'ordre des tours change son arrondi
```

**Une erreur reste la même.** Si un tour lit hors d'un tableau ou divise par zéro, c'est l'erreur du premier tour fautif qui se dit, avec sa ligne et son indice, comme
si les tours s'étaient joués l'un après l'autre, même si un tour plus loin est tombé avant.

À savoir : une boucle seule l'est souvent à cause d'une variable qui passe d'un tour à l'autre, ou d'une fonction qui écrit ; `soit` dans la boucle, et rendre une
valeur au lieu de l'écrire, suffisent souvent. Une boucle `en bandes` garde son sens : là, c'est vous qui promettez. Depuis la 0.959, `vtx druide` la dit aussi :
« sur tous les cœurs », ou « mais dans un seul fil », avec la fonction et la ligne en cause : une boucle qui prend dans la mémoire (un tableau, un objet, plusieurs
valeurs rendues) ne peut pas encore se partager. Un gène de l'ARN du Druide (`druide.arn`, une
ligne) décide à sa place : `partager * 0` (jamais), `partager MOLÉCULE 0`, `partager * 2` (toujours).

Tests : `tests/test_partage.py`.

## 44. Le cube va plus vite (0.955)

Rien à écrire de nouveau. Trois choses que vtx fait de lui-même dans les boucles :

```
cube toile @2 frequence 240;
fonction peindre(x0, y0, x1, y1, large, c) {
    pour j dans y0..y1 {
        pour i dans x0..x1 { @toile[j * large + i] = c; }
    }
}
fonction meler(a, b, k) {                       // deux couleurs, voie par voie
    soit q = 255 - k;
    soit rb = (((a & 0xFF00FF) * q + (b & 0xFF00FF) * k + 0x800080) >> 8) & 0xFF00FF;
    retour rb | ((((a & 0xFF00) * q + (b & 0xFF00) * k + 0x8000) >> 8) & 0xFF00);
}
```

- **Ce qui ne change pas sort de la boucle.** `j * large` se calcule une fois par ligne, pas une fois par point. Des entiers seulement, sans division : le
  calculer d'avance ne peut rien changer d'autre que le temps.
- **La page gardée d'un cube.** Un cube est fait de pages de 65 536 mots. Dans une boucle calme (rien n'y change la place des pages), chaque accès `@C[…]` garde la
  page où il était ; le suivant ne compare plus que son numéro. Une page gardée par cube nommé : lire une texture et écrire l'image ne se gênent pas.
- **Le bas d'un calcul.** Un mot a 128 bits. Quand un calcul finit par un masque (`& 0xFF00FF`), ou sert d'adresse, seuls ses bits bas comptent : `+ - * & | ^` et
  les décalages se font alors dans un seul registre. Le masque écrit en hexadécimal est ce qui le dit : c'est le Hex qui donne la vitesse.

| Chez Claude | 0.954 | 0.955 |
|---|---|---|
| peindre 1280 × 800 points | 4,7 à 5,4 ms | 1,5 à 1,8 ms |
| y mêler une couleur, point par point | 14,8 à 15,8 ms | 6,4 à 7,1 ms |

**vtx se compile plus légèrement** : la mémoire qu'il lui faut pour se forger lui-même passe de 3,5 à 2,2 Go, et son temps baisse d'un sixième.

**Pour les fenêtres** : un clic bref, appuyé et relâché entre deux images, n'est plus perdu (`souris()` le montre une fois) ; `__service(46, 0)` rend la taille de la
fenêtre telle qu'on l'a tirée (la largeur, et la hauteur au-dessus de 32 bits ; 0 : pas encore de fenêtre).

Tests : `tests/test_calme.py`.

## 45. Sucellos 1.0, Ogmios 1.0, les modules partagés (0.956)

### Un module importé deux fois sous le même nom est le même

Avant, `page.vtx` et `ogmios.vtx` qui importaient tous deux `su.vtx` en avaient chacun un : deux fenêtres, deux images. Maintenant, un module que le programme
(ou un module autour) a **déjà importé plus haut sous le même nom** est partagé :

```
importer "sucellos/su.vtx" comme su;
importer "sucellos/page.vtx" comme pg;          // page.vtx écrit aussi « importer "su.vtx" comme su; » : c'est le même
```

L'ordre compte : la boîte à outils d'abord, ce qui s'en sert ensuite. Sous un autre nom, c'est une autre copie, avec ses variables à elle.

**Le nom d'un module ne vaut que dans le fichier qui le donne.** Avant, `importer "atomes.vtx" comme at;`, écrit dans un module, changeait aussi les `at.sorties` des
autres fichiers, même quand `at` y était une variable. Un fichier importé sans nom (`importer "x.vtx";`) reste comme écrit à la place de l'import : il partage les noms
de celui qui l'importe.

### Dans un texte : `\r`

`\r` est le retour chariot (13). Un signe inconnu après `\` est maintenant une erreur, la même dans les deux compilateurs (vtxc128 rendait -1 sans rien dire).

### Sucellos : dessiner une fenêtre

Tout est dans `sucellos/su.vtx`. On ne construit pas la fenêtre pièce par pièce : à chaque image, on redit ce qu'on veut voir, et **chaque pièce rend ce qu'on en a
fait**. Rien n'est redessiné tant que rien ne bouge.

```
importer "sucellos/su.vtx" comme su;
fonction principal() {
    soit u = su.ouvrir("Le compteur", 600, 300);
    soit n = 0;
    tantque su.vivre(u) {
        soit p = su.marge(su.page(u), 24);
        su.ecrit(u, p.x, p.y, "Compté : " + texte(n), u.liv.lin, 1);
        su.haut(p, 50);
        si su.bouton_fort(u, su.gauche(su.haut(p, 40), 140), "Un de plus") { n += 1; }
        su.montrer(u);
    }
}
```

Une **place** est un rectangle dont on prend des morceaux : `su.haut(c, 40)` en rend le haut, et `c` devient ce qui reste ; `su.bas`, `su.gauche`, `su.droite` de
même ; `su.colonne(c, i, n, e)` : la i-ème de n colonnes ; `su.marge`, `su.bords`.

| Pièce | Ce qu'elle rend |
|---|---|
| `bouton(u, c, "…")`, `bouton_fort` | 1 quand on clique |
| `onglets(u, c, noms, choisi)` | l'onglet choisi |
| `menus(u, c, ["Fichier\|Ouvrir\|-\|Quitter", …])` | 100 × le menu + la ligne, une fois |
| `cocher(u, c, "…", etat)` | l'état, dans les quatre valeurs |
| `interrupteur(u, c, "…", oui)` | oui ou non |
| `curseur(u, c, "…", v, a, b)` | la valeur, de a à b |
| `champ(u, c, t, "indice")` | le texte écrit |
| `liste(u, c, lignes, choisi)` | la ligne choisie |
| `question(u, titre, dit, réponses)` | la réponse, de 1 ; 0 tant qu'on n'a pas répondu |
| `ouvrir_menu(u, n, x, y, lignes)` puis `choix_menu(u, n)` | un menu là où on veut (n : de 90 à 99) |
| `panneau`, `avancement`, `barre_etat`, `aide` (la bulle) | rien, ou la place qui reste |

`u.liv` est la livrée : la nuit, le bronze, le lin, et une couleur pour chacune des quatre valeurs (`su.couleur_de(u, etat)`). `su.copier(u, t)` et `su.coller(u)`
parlent au presse-papiers de Windows. `sucellos/page.vtx` est un éditeur de texte à plusieurs lignes (les couleurs du code, défaire, refaire, les marques) ;
`sucellos/orfevre.vtx` dessine l'or et l'émail (`bille`, `brin`, `corde`, `halo`).

`sucellos/gravure.vtx` grave des titres au burin, à toute taille : `soit b = gr.burin(1);` puis `gr.graver(u, b, x, y, "Ogmios", 40)` (40 points de haut ; rend où elle
finit) ; `gr.largeur_gravee(u, b, t, h)` la mesure ; `b.teinte = 0x6FB59F` l'émaille (0 : l'or). Quatre alphabets : 1 *celtique* (nos lettres, anguleuses comme taillées
dans le bois, avec leurs accents : elles se lisent), 2 *gaulois* (l'alphabet de Lugano, dit lépontique : p pour b et p, t pour d et t, k pour c, g et k), 3 *ogham*
(Irlande), 4 *runes* (le futhark ancien, germanique). Les lettres 2 à 4 sont tracées simplement, d'après la forme courante de chaque signe.

La vitrine montre tout : `vtx sucellos/vitrine.vtx`. (L'ancienne boîte,
`sucellos/sucellos.vtx`, reste pour le Gobatix d'avant.)

**Pour l'essayer sans fenêtre** : `su.jouer(u, x, y, boutons, touches, avec)` joue une image dont les gestes sont écrits d'avance, `su.photo(u, "image.ppm")` l'écrit.

Les services de fenêtre, pour qui écrit sa propre boîte : `__service(46, 1)` (Maj 1, Ctrl 2, Alt 4 : ce qui accompagnait la dernière touche lue),
`__service(46, 2)` (la croix a été cliquée, mais la fenêtre reste), `__service(59, k)` (le k-ième caractère du presse-papiers ; 0 le relit), `__service(60, x)`
(-2 commence, un caractère, -1 finit : copier).

### Ogmios 1.0

L'atelier est refait sur Sucellos. **F5** lance, **F7** avance d'une ligne, **F8** passe par-dessus, **F9** continue.

- **Des feuilles** ; le losange en bas dit l'état du programme, dans les quatre valeurs : inconnu (pas relu depuis son dernier changement), faux (une faute), vrai (il
  se compile), variable (il se compile, mais s'est arrêté en marche). Une faute est écrite au bout de sa ligne. Les fins de ligne d'un fichier sont gardées.
- **La paillasse** est ouverte d'office : le paragraphe où l'on écrit, en cases. **Une case est une instruction.** Elle lit des valeurs à gauche, en donne à droite.
  Tirer un fil relie, tirer une case la déplace (ses lignes suivent), un double clic la change, Suppr la retire, un clic droit en pose une neuve : le texte se
  réécrit tout de suite, et ce qu'on tape redessine les cases. Une ligne qui en porte plusieurs est d'abord dépliée. « Tous les paragraphes » montre le programme
  entier ; un paragraphe s'y déplace aussi, avec ses commentaires.
- **Le texte porte les mêmes atomes** (idée du créateur, 27 décembre) : dans la marge, l'atome de chaque ligne ; à la première ligne d'un paragraphe, celui de son rôle,
  et un ruban de sa couleur jusqu'à la dernière. Un clic sur un atome choisit sa case ; une case choisie éclaire son instruction. (Voir, « Les atomes dans le texte ».)
- **Un écran très fin** (4K sur un portable) : Voir, « Tout en plus grand ». Le choix est gardé d'une fois sur l'autre (`.vercintorix/ogmios.txt`, dans le dossier de
  l'utilisateur). Dans ses propres fenêtres : `u.e = 2`, et tout est deux fois plus grand ; rien d'autre à changer.
- **L'atome d'une case dit son rôle** : H ouvre un paragraphe, He le ferme, C calcule, Si demande, Mg répète, Ne affiche, O lit, Fe garde, Na range, N appelle…
  Ce que la case fait en plus s'accroche à côté : `Si·C`, une condition qui calcule. Le rôle est aussi écrit en toutes lettres. (`ogmios/atomes.vtx` : un mot à
  changer.)
- **Le cube**, à droite, est rangé comme Fischer. La masse des atomes d'un paragraphe dit sa colonne, sa signature (ce qu'il fait, sans les noms) dit sa place, et
  ses atomes se suivent sur le fil d'or. Trois vues : *Fischer* (tous les paragraphes), *Molécule* (celui où l'on est ; un clic sur un atome choisit sa case, et
  l'inverse), *Mots* (l'ADN, et la mémoire pendant le pas à pas). Deux paragraphes qui font la même chose : « existe déjà : … ». Cette place est la même
  que celle de `vtx formules` (section 46).
- **Le pas à pas** montre la pile des appels et les variables par leur nom ; un clic dans la marge pose un arrêt.
- **Le Druide** : « Que vois-tu ? », « Corrige », et le chat du parloir. **Fichier, Exemples…** : dix programmes, ouverts en copie.

`vtx installer` écrit maintenant Ogmios, Sucellos et les exemples à côté de vtx, chacun dans son dossier : un programme à soi peut importer `sucellos/su.vtx`.

`vtx pas PROG DOSSIER` et `vtx mots PROG DOSSIER` écrivent leurs fichiers (code.pas, code.sym ; code.mots, code.carte) dans ce dossier, plus à côté du programme.

Tests : `tests/test_ogmios.py`, `tests/test_sucellos.py`, `tests/test_ecrire.py`.

## 46. Une variable qui n'a pas encore de valeur ; un programme en molécules (0.957)

### Encore inconnue

Une variable se lit quand elle a sûrement une valeur. Avant, celle-ci montrait 0 quand `c` est faux, sans un mot :

```
si c { soit r = 5; }
afficher(r);
    erreur ligne 2 : « r » est inconnue dans certains cas : elle ne reçoit sa valeur que si l'on passe par la ligne 1 ; donnez-lui une valeur avant
```

vtx suit chaque fonction, instruction après instruction. « Sûr » : une valeur par tous les chemins. « Dans certains cas » : par l'un d'eux seulement (un `si`, une boucle
qui peut ne pas se jouer, `essayer`). « Encore inconnue ici » : par aucun (`afficher(x); soit x = 3;`). La réponse est toujours la même : donner une valeur avant, là où la
variable doit vivre.

```
soit r = 0;
si c { r = 5; }
afficher(r);
```

- Une sortie compte : après `si a > 1 { retour 0; } sinon { a = 2; }`, la suite ne lit que l'autre branche.
- Les quatre valeurs font le tour : un `selon` qui dit `vrai`, `faux`, `inconnu` et `variable` n'a pas de cinquième cas.
- La variable d'une boucle `pour` se lit encore après elle.
- Pas encore suivies : les variables qu'une fonction sans nom écrit.

**Une fonction que rien n'appelle est lue aussi.** Un nom que rien ne déclare s'y dit maintenant, comme ailleurs. (Un fichier où il n'y a rien à lancer est un module : il se
sert de ce que le programme lui donne ; vtx ne lui reproche rien d'autre.)

### `sinon`, puis une comparaison

`t[i] sinon 0 == y` se lisait `t[i] sinon (0 == y)`, sans un mot, quand on voulait presque toujours `(t[i] sinon 0) == y`. vtx demande maintenant les parenthèses, pour `==`,
`!=`, `<`, `>`, `<=`, `>=`, `et`, `ou`. `t[i] sinon 3 + 4 * 2` et `a sinon b sinon c` n'ont qu'une lecture : rien ne change.

### Un `si` en valeur dans une tête

```
si f(si c { 4 } sinon { 5 }, 2) == 42 { … }
pour x dans si c { grands } sinon { petits } { … }
pour i dans 0..(si c { 3 } sinon { 5 }) { … }
```

La valeur se calcule une fois, avant l'instruction. Refusé là où ce serait faux : après `&&` ou `||` (elle ne se calculerait pas toujours), dans la condition d'un `tantque`
(elle se relit à chaque tour) ; vtx dit de la ranger d'abord dans une variable.

### `continuer dehors;`

`continuer` avec une étiquette ne passait que le tour de la boucle du dedans, qui allait ensuite jusqu'à son bout : `dehors: pour i … { pour j dans 0..3 { si j == 1 { continuer
dehors; } … } }` jouait encore `j = 2`. Faux sans un mot depuis la 0.943 ; il quitte maintenant toutes les boucles du dedans. `arrêter dehors;` était juste.

### `dunon;` et les mots de 128 bits

Un programme `dunon;` qui se sert aussi d'un mot de 128 bits (`1.5Q`, `metal_f0`, un `point`…) a un code machine de 128 bits. Un entier négatif y devenait un flottant
immense (`flottant(-28)` : 1,8 × 10¹⁹) ; il garde son signe. Et une valeur ou une variable qui s'appelle `matiere` ou `point` ne suffit plus à faire passer tout le programme
en 128 bits : la vue de Gobatix va deux à trois fois plus vite.

### Les molécules : `vtx formules`

```
vtx formules prog.vtx
la ligne le nom        masse  colonne  signature          la formule
7        moitie        17     263      #8B3308F6D876FBF6  H C He
13       saluer        245    2271     #14F68C4BA1FFD1F2  H Mg SiNaC Ne Cs He
         le programme  671    3268     #878A26A07E47B218  H Au Na OFZn SiC NeNC N Ra Ne He
```

Une seule règle, pour vtx et pour Ogmios (`ogmios/lire.vtx`, `ogmios/molecules.vtx`) : un paragraphe est une molécule, une instruction est un atome.

- **La formule** : ses atomes comptés, dans l'ordre où ils paraissent ; ce qu'une instruction fait en plus est accolé (`SiC` : une condition qui calcule).
- **La masse** : celle de ses vrais atomes. Elle choisit la colonne du cube (4096 colonnes), comme la chaîne d'une molécule dans la projection de Fischer.
- **La signature** : ce que fait le paragraphe. Ni les noms, ni les blancs, ni les commentaires, ni la place dans le fichier n'y comptent. Elle choisit la place dans la
  colonne. Deux paragraphes de même signature font la même chose ; vtx le dit à côté.

Un ADN se lit aussi (`vtx formules prog.adn`) : le texte qu'il garde.

### Deux versions d'un programme : `vtx comparer`

```
vtx comparer avant.vtx après.vtx
changé    : unaire  (ligne 9894)  H SiN₇ N₁₉  ->  H SiN₆ N₁₉
renommé   : plus_grand  ->  le_plus_grand
neuf      : dans_niveau  (ligne 3046)  H Mg SiCN He₂
parti     : essai
pareils   : 1863 paragraphe(s)
```

Paragraphe par paragraphe. En déplacer un, le renommer, le réindenter, le commenter : rien n'a changé. Un programme et son ADN se comparent aussi, ou deux ADN. Dans Ogmios :
Programme, « Ce qui a changé depuis l'ouverture ».

Tests : `tests/test_inconnues.py` (dont 160 programmes au hasard, joués par tous leurs chemins), `tests/test_tetes.py`, `tests/test_molecules.py` (chaque paragraphe de chaque programme du dépôt).

## 47. La carte graphique dans une application (0.958)

Depuis la 0.8, `taranis;` envoie toutes les boucles à la carte graphique : c'est ce qu'il faut à un film ou à un jeu, où tout se joue là-bas. Une application (un modeleur,
un tableur) est faite autrement : elle vit sur le processeur, ne redessine que ce qui change, et ne veut la carte que pour une image. Quatre mots le lui permettent, dans un
programme `taranis;` :

| Le mot | Ce qu'il fait |
|---|---|
| `carte_ouverte()` | 1 : il y a une carte, elle est prête ; 0 : il n'y en a pas (ou une boucle vient d'y échouer) |
| `carte_lit(f, n)` | les n premiers mots de la fréquence f de l'étage 2 : le processeur les écrit, la carte les lit |
| `carte_ecrit(f, n)` | ces n mots : la carte les écrit ; le processeur qui les lit les fait redescendre (f = 256 : l'écran, l'étage 1) |
| `carte_change(f, i, n)` | le processeur vient de changer n mots à partir du mot i : la carte les reprendra avant sa prochaine boucle |

```
taranis;
cube matiere @2 frequence 40;
cube image   @2 frequence 41;
soit carte = carte_ouverte();
carte_lit(40, 1 << 20);
carte_ecrit(41, 800 * 600);
…
@matiere[i] = 5; carte_change(40, i, 1);                       // un coup de pinceau : un mot part, pas le monde
si carte { pour i dans 0..480000 en segments { @image[i] = couleur(i); } }
```

- **Un programme qui s'en sert n'envoie à la carte que ses boucles `en segments`.** Ses boucles `en bandes` restent sur les cœurs du processeur : elles servent au reste (les
  mesures, les boutons, les fichiers).
- **Un oubli se dit.** Une boucle qui lit un cube nommé que rien n'annonce, ou qui en écrit un autre que ceux de `carte_ecrit`, arrête le programme et dit la ligne et le mot à
  écrire. Reste à savoir : un mot changé sans `carte_change` garde son ancienne valeur sur la carte.
- **Les boucles se promettent** : le compilateur prouve que deux tours n'écrivent jamais au même endroit. Il lit maintenant les adresses faites d'une somme (`base + i * 4 +
  k`) et les `<<`. `taranis_dire;` dit, à la forge, chaque boucle : à la carte, ou au processeur et pourquoi.
- **`&&` et `||`** peuvent lire un cube ou appeler une fonction dans une boucle de la carte ; le côté droit ne se calcule que s'il le faut, comme ailleurs.
- **Un fil ne va pas chercher une page partie** : une boucle `en bandes` qui lit une partie écrite par la carte s'arrête et le dit. La lire une fois avant la boucle suffit.
- Si une boucle échoue sur la carte, elle se rejoue sur le processeur, et `carte_ouverte()` rend 0 ensuite : l'application continue sans elle.

Sans carte, sous Linux, sur Lugus, les quatre mots ne font rien et rendent 0 : le programme donne les mêmes nombres. `VTX_TARANIS=bavard` raconte chaque passage.

**Pour tous les programmes `taranis;`** : une boucle qui reste au processeur ne fait plus redescendre tout ce qui est sur la carte, seulement ce qu'elle lit ; et une fenêtre
dont on change la taille rend la mémoire de l'ancienne image.

### Un texte dans l'accolade d'un texte

```
afficher(f"{trouver(ages, "Ana")} ans, {si n > 1 { "plusieurs" } sinon { "un seul" }}");
```

Avant, le premier guillemet de l'accolade fermait le texte. Un texte écrit dans une accolade tient sur sa ligne.

### Une énumération et une fonction du même nom, dans un module

`enumeration Brosse { pinceau, degrade }` et `fonction degrade(…)` dans le même fichier : importé `comme en`, la valeur devenait introuvable (`en.Brosse.degrade`). Elle garde
son nom.

Un exemple : `taranis/carte_application.vtx`. Tests : `tests/test_carte_application.py`, `tests/ecriture/formes.vtx`.

## 48. Ce que vtx dit de plus (0.959)

- `vtx druide` : les boucles « en bandes », sur tous les cœurs ou dans un seul fil, et pourquoi (section 43).
- `vtx forger PROG.vtx -o NOM` quand le programme d'avant tourne encore, ou quand le dossier n'existe pas : vtx le dit et rend 1. Avant, il disait « écrit » sans avoir rien écrit.
- Sur la carte graphique, une petite différence (`(w >> 24) & 255 - (w >> 56)`) et le reste d'un nombre négatif s'écrivent autrement, toujours en 64 bits : le pilote d'une carte
  NVIDIA (621.47) se trompait sur la première écriture. Rien à changer dans vos programmes ; les forger de nouveau suffit.

La 0.959 est surtout celle de Gobatix : la retopologie vivante et la peau Hex (`gobatix/LISEZMOI.md`).

## 49. La révision depuis la base (0.960)

À partir de la 0.960, le langage n'évolue plus que dans le compilateur écrit en vtx (`vtxc/vtxc128.vtx`). `vtx128.py` et la machine Rust restent ce qu'ils sont : les
témoins de tout ce qui existait avant. Aucun programme d'avant ne change de sens, sauf pour ce que dit ce premier tableau.

**On compare et on copie le contenu, pas la place**

| Écriture | Ce qu'elle fait |
|---|---|
| `a == b` entre deux structures, deux tableaux, deux dictionnaires | compare ce qu'ils contiennent, jusqu'au fond. Avant : leur place en mémoire. `le_meme(a, b)` demande encore si c'est le même objet |
| `copie(t)` | copie jusqu'au fond : changer la copie ne touche plus l'original |
| `contient(points, p)`, `indice(points, p)` | cherchent par le contenu |
| `[[0; 3]; 3]` | trois lignes différentes, et non trois fois la même |

**Les dictionnaires s'écrivent**

```
ages est { "Ana": 12, "Bel": 40 }
ages["Cid"] = 7
ages["Ana"] += 1
afficher ages["Zoé"] sinon 0
pour nom, age dans ages : afficher nom, age
carres est { 1: 1, 2: 4, 3: 9 }          // des nombres pour clés
```

**Les formes** : une valeur qui est ceci, ou cela. La question exige tous les cas.

```
forme Figure { cercle(rayon: flottant), rectangle(l, h), vide }
fonction aire(f: Figure): flottant :
    rend f ?
        cercle(r)       : 3.14 * r * r
        rectangle(l, h) : flottant(l * h)
        vide            : 0.0
si figure est cercle : afficher "rond"
```

**Les tournures**

- `répéter : … jusqu'à C`, `répéter jusqu'à C :`, `pour chaque x dans t faire`, `pour i allant de 1 à 3`, `fin`, `fin si`, `fin pour`, `fin fonction`.
- `(a, b) est bornes(t)`. `p.poser(3)` : `poser(p, 3)`, quand `p` est d'une structure du programme.
- Une fonction d'une ligne : `fonction double(x) : rend 2 * x`, `fonction signe(n) : si n < 0 { rend -1 } sinon { rend 1 }`, avec ou sans type, avec ou sans
  `touche rien`.
- `afficher si n > 2 { "grand" } sinon { "petit" }`, `afficher [1, 2]`, `afficher -n`.
- `non x` sur un logique rend un logique : non inconnu reste inconnu, non variable reste variable.
- `importer "outils.vtx" comme o`, sans point-virgule ; l'ordre des modules ne compte plus, et deux modules peuvent s'importer l'un l'autre.

**Les majuscules ne comptent nulle part** : ni dans les mots du langage, ni dans les noms du programme, ni dans un module (`Fonction Triple` s'appelle
`outils.triple`), ni dans une réaction (`-> T` et `t` sont la même liaison). Restent distincts deux noms du même endroit qui ne diffèrent que par là (`H` et `h`), et les
textes entre guillemets.

**Du C, du Python, un cahier de cours.** `vtx corriger PROG.vtx` reconnaît un programme écrit comme ailleurs (C, Python, JavaScript, Rust, « IF … THEN … ENDIF ») et le dit
dans la grammaire de vtx ; `--annuler` le rend. Le compilateur, lui, ne devine jamais : il dit « c'est écrit comme en C » et propose la commande.

**Une autre langue, sur demande.** Le français est la langue de vtx. `vtx traduire PROG.vtx norvégien` (ou `anglais`) écrit le même programme avec les mots de l'autre langue,
à côté ; `vtx traduire PROG.norsk.vtx` le remet en français. `vtx dictionnaire` montre les 327 mots (`docs/vtx-dictionnaire.md`).

**La carte graphique** : dans une boucle qui part sur la carte, `si x < t[i] { t[i] = x; }`, `si x > t[i] { t[i] = x; }` et `t[i] += x` se font d'un seul geste, en 64 bits,
même si plusieurs calculs visent la même case (l'extension `VK_KHR_shader_atomic_int64` ; sans elle, la boucle reste au processeur, avec les mêmes nombres).

**Réparé** : une promesse « touche rien » n'est plus dite rompue à cause de la fonction écrite juste après elle.

## 50. Ce qui vit (0.961)

### `vaut` : c'est toujours vrai
```
largeur est 3
hauteur est 4
aire vaut largeur * hauteur
largeur devient 10
afficher aire                       // 40
```
`aire` n'est pas rangée : la lire la calcule. Elle ne se change pas (`aire devient 5` est refusé). `pourquoi aire` répond par la formule, puis par ce dont elle dépend.

### `quand` : on agit au moment où on l'apprend
```
quand aire > 20 : afficher "trop grand :", aire        // une fois, quand cela devient vrai
quand aire change : afficher "maintenant", aire        // à chaque nouvelle valeur
```
Il s'écrit dans le même paragraphe que ce qu'il surveille, après sa première valeur. Le compilateur sait où ces variables changent : il regarde là, et nulle part ailleurs. Un `quand` ne se
déclenche pas lui-même ; deux qui se déclenchent en rond sont refusés, avec leurs lignes.

### `les deux` : la réponse à « variable »
- **Dans une formule**, la valeur est double : `troupes vaut attaque ? { vrai : 100, faux : 10, inconnu : 40, variable : les deux }`. `afficher troupes` montre « 100 ou 10 ». Un calcul s'arrête
  et le dit, sauf si l'on a prévu quoi faire (`troupes sinon 0`, `troupes ? { … }`). `quand troupes > 5` attend que ce soit vrai des deux côtés. Trois variables doubles au plus.
- **Là où l'on agit**, les deux paragraphes s'ouvrent, et ce qu'ils affichent se lit côte à côte.

### `ensemble` : autant de paragraphes que l'on veut
```
ensemble :
    "les guetteurs" :
        pour nom dans ["Ana", "Bel"] : afficher nom, "veille"
    si eau > 9 : afficher "la digue lâche"
    si vent > 50 : afficher "on rentre les bêtes"
```
Chacun a son titre, ou sa condition : il n'est ouvert que si elle est vraie, et plusieurs peuvent l'être à la fois. Une colonne chacun ; au-delà de 110 lettres, les suivantes passent dessous. Aucun
ne passe avant l'autre : ce que l'un change, un autre ne peut ni le lire ni le changer, le compilateur le refuse. (Aujourd'hui, le même cœur les joue l'un après l'autre ; cette règle permettra
de les donner à plusieurs.)

### Les broches : `écoute`, `parle`, `se tait`
```
ligne écoute le clavier
radio écoute "localhost:7000"
tic écoute toutes les 500 ms
quand radio parle : afficher "radio :", radio          // à chaque ligne reçue, même la même
quand ligne change : afficher "nouvelle :", ligne      // seulement si elle est différente
quand radio se tait : afficher "la liaison est coupée"
```
Le programme se lit d'abord de haut en bas. Puis, au lieu de finir, il s'endort, et le système le réveille dès que l'une des broches parle. Il ne va pas les voir l'une après l'autre. Ce qui est
arrivé au même moment change en une seule phrase, puis les `quand` regardent.
- Une source : le clavier, une liaison du réseau (ligne par ligne), ou une durée (ms, secondes, minutes, heures). Seize broches au plus, au premier niveau du programme.
- `radio se tait` écrit seul : on ne l'écoute plus. Une liaison impossible se tait tout de suite.
- Le programme finit quand plus personne ne peut parler, ou avec `quitter(0)`. Des minuteries seules le tiennent éveillé ; à côté d'une broche qui s'est tue, non.
- Mesuré : trois minuteries guettées pendant deux secondes. En rond, 17 millions de tours et un cœur entier ; avec des broches, 7 millisecondes de calcul.
- Sous Linux, un seul appel (`poll`) guette toutes les broches. Windows ne sait pas guetter ensemble un clavier, un tube et une liaison : chacune a son lecteur, un fil qui dort.
- `attendre(ms)` ne tourne plus en rond non plus.

### Un module est un seul module
Deux modules qui en importent un troisième sous le même nom partagent le même, même si le programme ne l'importe pas. (Avant : une copie chacun, sans mémoire commune, ou « ce cube recouvre les
fréquences d'un autre ».)

## 51. Plusieurs nombres à la fois (0.964)

Rien de nouveau à écrire : une boucle « pour » dont les tours ne se gênent pas, et qui calcule en `flottant_64`, joue quatre tours à la fois dans un seul cœur. Si elle contient un « tantque »
(chaque pas attend le précédent), elle en joue huit : pendant qu'un groupe de quatre attend, l'autre avance. Les cœurs se partagent la boucle par-dessus, comme avant.

```
pour i dans 0..longueur(a) {
    o[i] = (a[i] * 0.5D + 1.0D) * a[i] - 2.0D;      // quatre à la fois
}
```

- **Les mêmes bits.** Chaque nombre garde son arrondi sur la grille des quits. Le résultat est celui d'avant, au dernier bit.
- **« si » et « tantque »** : les quatre tours suivent les deux chemins ; un masque éteint ceux qui n'y vont pas.
- **Un nombre hors de la zone sûre** (plus grand que 2^128, plus petit que 2^-128, inconnu, variable, une division par zéro) : le groupe est rejoué un tour après l'autre. Soixante-quatre groupes
  dans ce cas, et la boucle finit comme avant.
- **Ce qui reste un à la fois** : une somme à virgule d'un tour à l'autre (`s = s + a[i]` : l'ordre changerait son arrondi), un tour qui lit ce que le précédent a écrit, les boucles « tantque »
  du dehors, les boucles trop courtes pour que se préparer en vaille la peine, et les calculs où il n'y a que des entiers.
- `vtx druide PROG.vtx` le dit, boucle par boucle : « dans chaque cœur, 4 tours à la fois ».
- Il faut un processeur qui a l'AVX2 et le FMA (Intel depuis 2013, AMD depuis 2015 à peu près) ; sur un autre, le même exécutable calcule comme avant.
- L'exemple : `exemples128/quatre_a_la_fois.vtx`, les mêmes calculs dits des deux façons.
