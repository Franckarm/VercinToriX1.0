# Commencer avec Vercintorix (0.962)

Ce guide va de zéro à un premier programme en vtx (mots de 128 bits). Les commandes sont pour Windows (PowerShell) ;
sous Linux, enlevez `.exe` et remplacez `\` par `/`. La référence du langage : `docs\vtx-langage.md`.

## 1. vtx, sans Rust ni Python

Le paquet porte une graine : `graine\vtx_graine.exe`, vtx forgé par vtx. L'essai (`essai-VERSION.bat`) la prend
comme père la première fois, puis le vtx de l'essai précédent : le père reconstruit vtx depuis ses sources
(`vtx_pere.exe construire .` : l'assembleur, le prélude, le runtime et Ogmios recopiés en vtx, puis le point fixe).
Le nouveau est **`vtx_neuf.exe`**. Rien n'est construit par Rust ni par Python.

## 2. Écrire dans Ogmios

Ouvrez **Ogmios vtx** (le raccourci du Bureau, ou `ogmios_vtx.exe`). Une page neuve attend ; écrivez une ligne, puis **F5** :

```
afficher "Bonjour, Vercintorix !"
```

- **F5** enregistre, compile et lance ; ce que le programme écrit vient en bas, à mesure. S'il pose une question (`demander`), une case
  s'ouvre pour la réponse.
- À droite du texte, **la paillasse** : votre programme en cases, une par instruction. Tirez une case pour la déplacer, un fil pour relier, double-cliquez pour changer ;
  le texte suit. Et quand vous tapez, les cases suivent.
- Une feuille vide propose huit débuts de programme, à droite ; « + poser une case » en ajoute sans code. Le texte et les cases sont le même programme.
- **Le Druide** corrige, conseille, et traduit quand on le lui demande : « traduis en norvégien » (section 49 de la référence).
- **Tab** finit le mot proposé. Entrée après `:` ouvre un bloc, Retour arrière le referme.
- Une erreur se lit au bout de sa ligne. **Corriger (le Druide)**, dans le menu Programme, relit les mots mal écrits, le guillemet, la parenthèse ou le crochet
  oublié ; Ctrl+Z le remet comme avant.
- **F7** joue le programme ligne après ligne : la pile des appels, les variables par leur nom.
- **Fichier, Exemples…** : treize programmes entiers, ouverts en copie.

## 2 bis. Le premier programme

Un fichier `guet.vtx`, sans rien d'autre que des phrases. La fin de la ligne finit la phrase, le retrait fait le bloc ; ni point-virgule, ni
accolade. Les majuscules ne comptent pas.

```
nom est "Brennos"
guetteurs est 3
Afficher "Bonjour", nom
guetteurs devient guetteurs + 1

attaque est vrai d'après "le guetteur du nord"
attaque est faux d'après "le guetteur du sud"
attaque ?
    vrai     : afficher "aux remparts"
    faux     : afficher "on dort"
    inconnu  : afficher "on envoie un éclaireur"
    variable :
        afficher "on réunit le conseil"
        pourquoi attaque

pour i de 1 à guetteurs :
    si i == 2 :
        afficher "le deuxième monte la garde"
    sinon :
        afficher i, "dort"
```

| Phrase | Ce qu'elle fait |
|---|---|
| `x est E` | dit x, une fois |
| `x devient E` | change x |
| `x est E d'après S` | un témoignage : il s'ajoute à ceux d'avant, il ne les efface pas |
| `E -> f -> g(2)` | transforme : E passe par f, puis par g |
| `E ?` et ses réponses en retrait | demande : chaque réponse possible a la sienne, ou la faute est dite |
| `si … :`, `sinon :`, `tant que … :` | une condition ; la suite sur la même ligne, ou en retrait dessous |
| `pour x dans liste :`, `pour i de 1 à 5 :`, `répéter 3 fois :` | recommencer |
| `fonction f(a, b) :` … `rend E` | une fonction |
| `pourquoi x` | les témoins de x |

Un mot mal écrit ? `vtx_neuf.exe corriger guet.vtx` le relit ; l'original reste à côté (`guet.vtx.avant`). Dix programmes écrits ainsi :
`exemples128\phrases`. Tout le reste : `docs\vtx-langage.md`, section 35. L'écriture d'avant (`soit x = 3;`) marche toujours.

## 2 ter. Lancer un programme

```
vtx_neuf.exe programme.vtx [ARGUMENTS…]     jugé (ses exemples, ses promesses), forgé en code machine, puis lancé
vtx_neuf.exe forger programme.vtx -o p.exe  l'exécutable seulement
vtx_neuf.exe juger programme.vtx            ses exemples et ses promesses, sans rien écrire
vtx_neuf.exe aide                           tous les verbes
```

**L'ADN** : un programme rangé avec ses témoins, son texte et ses modules. Un `.adn` se lance seul, sur une autre machine aussi,
sans aucun autre fichier que vtx ; il est vérifié et réparé d'abord.

```
vtx_neuf.exe ranger programme.vtx           programme.adn
vtx_neuf.exe programme.adn [ARGUMENTS…]     vérifié, réparé s'il le faut, puis lancé
vtx_neuf.exe relire programme.adn saine.adn ce qui était abîmé, et la copie saine
vtx_neuf.exe refaire abime.adn              trop abîmé pour ses témoins : refait depuis son texte, si celui-ci est vrai
vtx_neuf.exe carte programme.adn            ce qu'est chaque fonction, ce qu'elle touche, qui l'appelle
vtx_neuf.exe eprouver programme.adn 70      ce qu'il rend avec 70, noté dans l'ADN ; sans argument : tout ce qui est noté, rejoué
vtx_neuf.exe apprendre programme.adn        ses souvenirs (ce que ses réactions ont déjà calculé) gardés pour la fois suivante
```

**D'où vient une valeur** : `vtx_neuf.exe pourquoi programme.vtx` lance le programme, puis remonte ce qu'il montre de ligne en ligne,
jusqu'aux nombres et aux entrées dont cela vient ; `vtx_neuf.exe pourquoi programme.vtx total` : la variable `total`.

**Deux versions d'un programme** : `vtx_neuf.exe comparer avant.vtx après.vtx` dit ce qui a changé, paragraphe par paragraphe ; déplacer, renommer, commenter ne compte
pas. `vtx_neuf.exe formules programme.vtx` : la formule de chaque paragraphe, et sa place dans le cube (celles d'Ogmios).

**vtx lui-même** : `vtx_neuf.exe construire .` le refait depuis ses sources ; `vtx_neuf.exe version` dit sa version.

Tout cela se fait sans Rust ni Python. La machine Rust (`vtx-rs`) ne sert plus que de témoin, dans les vérifications.

Une erreur donne la ligne et ce qui ne va pas (`erreur ligne 3 : symbole attendu : « ; »`) ; un « ; » oublié est
signalé à la ligne suivante. Un « ; » de trop ne dit rien.

**Ce qui peut manquer** (une case, un diviseur, un fichier, un nombre dans un texte) se demande (0.950). Sans rien demander, le programme
s'arrête et dit la ligne ; avec `sinon`, on dit quoi prendre à la place ; avec `?`, on répond à chaque cas :

```
age est nombre(demander("Ton âge ? ")) sinon 0
afficher noms[7] sinon "personne"
total / combien ?
    vrai(m)  : afficher "en moyenne", m
    faux     : afficher "personne : pas de moyenne"
    inconnu  : afficher "on ne sait pas"
    variable : afficher "deux réponses contraires"
```

Faux : on sait qu'il n'y en a pas. Inconnu : personne n'a rien dit. Variable : deux réponses contraires. Tout est dans
`docs/vtx-langage.md`, section 39.

**Une variable se lit quand elle a une valeur** (0.957). `si c { soit r = 5; } afficher(r);` est refusé : quand `c` est faux, `r` est inconnue. On lui donne une valeur
avant : `soit r = 0;`, puis `r = 5;` dans le `si`.

**`afficher` ou `sortie` ?** `afficher(x)` écrit en clair : un entier signé (`-2`), un flottant (`3.5`), un logique
(`variable`), un texte. `sortie(x)` écrit le mot de la machine tel quel (sans signe : en 128 bits, −2 s'écrit
340282366920938463463374607431768211454) : c'est le canal des tests.

## 3. Ogmios

Le texte à gauche, **la paillasse** au milieu, **le cube** à droite, et en bas ce que le programme dit. Le losange de la barre du bas dit l'état du programme, dans les
quatre valeurs de vtx : inconnu (pas relu), faux (une faute), vrai (il se compile), variable (il se compile mais s'est arrêté en marche).

Chaque case porte **un atome, qui dit son rôle** : H ouvre un paragraphe, He le ferme, C calcule, Si demande, Mg répète, Ne affiche… Le rôle est aussi écrit en toutes
lettres. Le cube range les paragraphes d'après ces atomes ; s'il écrit « existe déjà », un autre paragraphe fait la même chose.
Tout est dans `docs\vtx-langage.md`, section 45. Un programme qui dessine (`presenter()`) ouvre sa propre fenêtre.

L'extension pour VS Code (`editeur\vscode-vtx`) donne aussi les couleurs du langage et Ctrl+Maj+B pour lancer.

## 4. Premiers programmes

Les exemples de Lugus sont dans `exemples128` (`LISEZMOI.md` les présente). Trois pour commencer :

**Bonjour** :

```
fonction principal() {
    afficher("Bonjour, Vercintorix !");
    afficher(6 * 7, 3 - 5, 7 / 2, 7.0 / 2);     // 42 -2 3 3.5
}
```

**Les quatre valeurs** : un `logique` ne sert pas de condition de `si` ; `selon` traite les quatre cas. Le flottant
porte aussi son état : 0/0 n'est pas un nombre, c'est une contradiction.

```
fonction dire(l: logique) {
    selon l {
        vrai { afficher("fermée"); }
        faux { afficher("ouverte"); }
        inconnu { afficher("personne n'a regardé"); }
        variable { afficher("les témoins se contredisent"); }
    }
}

fonction principal() {
    soit capteur_a: logique = vrai;
    soit capteur_b: logique = faux;
    dire(fusion(capteur_a, capteur_b));     // les témoins se contredisent
    dire(fusion(capteur_a, inconnu));       // fermée
    dire(et4(capteur_a, capteur_b));        // ouverte
    soit q = 0.0 / 0.0;
    selon etat(q) {
        variable { afficher("0/0 : une contradiction, pas un nombre"); }
        autre { afficher("autre"); }
    }
}
```

**Le cube** : un point de matière, un cube nommé, l'ADN.

```
cube relief @2;

fonction principal() {
    soit braise = #FF6020;
    afficher(braise.r, braise.etat);                  // 4294967295 vrai (chaque couleur sur 32 bits)
    pour i dans 0..4 {
        @relief[i] = i * 10;
    }
    afficher(@relief[3], texte_adn(adn"GATTACA"));    // 30, puis les 64 bases du mot
}
```

## 5. L'essentiel du langage en quelques lignes

- Une instruction finit par `;` ; un bloc est entre `{ }` ; un commentaire commence par `//`.
- `soit x = 5;` crée une variable ; `x = x + 1;` la change. Types : entier (128 bits, par défaut), `flottant` (`1.5`, quaternaire de 128 bits), `flottant_64` (`1.5D`), `logique`, `texte` (`"abc"`), `point` (`#FF6020`), ou une structure.
- `si … { } sinon { }`, `tantque … { }`, `pour i dans a..b { }` (b exclu), `arrêter;`, `continuer;`.
- `fonction nom(a, b: flottant): flottant { retour …; }`.
- La mémoire : quatre étages, chacun fait de cubes (les fréquences) ; `@2[100]` lit ou écrit la place 100 de l'étage 2 ; un cube se nomme : `cube relief @2;` puis `@relief[i]`.
- `structure Point { x, y }`, puis `soit p = Point { x: 1, y: 2 };` et `p.x`.
- Le cube : le point de matière `#RRGGBB` (`p.r`, `p.v`, `p.b`, `p.etat`…), les quits (`x.q(i)`, `<<q`, `min4`…), les tableaux `de quits` et `de logique` (64 valeurs par mot sur Lugus).
- La logique : `vrai`, `faux`, `inconnu`, `variable`, et `et4`, `ou4`, `non4`, `anti`, `fusion`, `consensus`, `selon`.
- Plusieurs cœurs : `pour i dans 0..n en segments { … }`, ou simplement plusieurs appels de fonctions à la suite : le compilateur range lui-même dans des accords ce qui peut tourner en même temps.
- `afficher(x)` écrit un résultat en clair (`afficher(a, b, c)` : plusieurs sur une ligne) ; un tableau, une structure, une énumération se montrent comme ils s'écrivent (`[1, 2]`, `Point { x: 1, y: 2 }`, `gomme`) ; un texte se colle avec `+` (`"n = " + n`) ; maths : `racine sinus cosinus tangente exponentielle logarithme puissance arctangente plancher plafond pi()` ; hasard : `hasard(n)`, `hasard_entre(a, b)`, `hasard_flottant()`, `graine(n)` (reproductible) ou `graine_bruit()` (imprévisible), `bruit()`, `bruit_logique()`.
- `importer "fichier.vtx" comme f;` reprend un autre fichier (`f.aire(2.0)`) ; un programme s'importe aussi, son `principal` est laissé de côté.
- `exemple aire(1.0) == pi();` : un exemple, rejoué avant chaque forge ; faux, il arrête tout.

La référence complète est `docs\vtx-langage.md`. Les programmes du paquet (`feu`, `ombre`, `logique`, `genomique`, `compression`…) sont autant d'exemples plus grands.
