# Gobatix 1.0, le modeleur

Écrit en vtx, sur Sucellos. La pièce est dessinée par la carte graphique (Taranis) ; sans carte, par le processeur, en plus gros points tant que ça bouge.

```
gobatix                      une boule d'argile sur le plateau
gobatix casque.gob           un modèle
```

## La souris

| | |
|---|---|
| à gauche, sur la pièce | l'outil choisi |
| à gauche, à côté ; ou à droite | tourner |
| au milieu | déplacer |
| la molette | approcher |

`1` de face, `3` de droite, `7` de dessus, `9` de dos, `F` tout voir. `+` et `-` : la taille du pinceau. `X` : la symétrie. `Ctrl+Z`, `Ctrl+Y` : annuler, refaire.

## Les cinq salles

**La Forge** sculpte. Creuser pose de l'antimatière : rien n'est perdu, « Rendre » fait revenir la forme.

| Touche | L'outil | Touche | L'outil |
|---|---|---|---|
| `P` | Poser | `V` | Graver, un trait fin |
| `C` | Creuser | `E` | Peindre |
| `L` | Lisser | `B` | Relief : sculpte le dessin du matériau (briques, écailles, écorce) |
| `G` | Gonfler | `R` | Rendre ce qui a été creusé |
| `A` | Aplatir | `I` | Pipette |
| `T` | Tirer la matière | `K` | Remplir tout le morceau |
| `W` | Fenêtre : choisir | `O` | Morceau : choisir d'un clic |
| `D` | Déplacer ce qui est choisi (avec `Maj` : le doubler) | `Suppr` | effacer ce qui est choisi |

**L'Atelier** peint la pièce. **La Toile** dessine, sur seize calques. **Le Chaudron** fait un matériau, puis le pose à la Forge ou à l'Atelier. **La Vannerie** tresse la
pièce en polygones, au nombre voulu, et écrit ses fichiers : `.glb` (jeux, Blender), `.obj`, `.stl` (imprimante 3D), `.ply`, `.peau`.

## La Vannerie : le tissu et sa peau

- **Suivre les formes** : des quadrilatères rangés le long des formes et des arêtes vives. C'est la retopologie, celle que l'on veut pour animer ou pour texturer. « Adaptés » met plus
  de polygones là où il y a du détail ; « Réguliers », partout les mêmes.
- **Le tissu tient à la pièce** (0.961) : avant de tisser, Gobatix trouve l'ossature, les arêtes vives et les coins, même adoucis. Le tissu est tendu dessus : une ligne de faces passe sur chaque
  arête et n'en sort pas, et les pôles vont se loger dans les coins, comme les pentamères d'un virus sur ses sommets. Un sommet garde la pente de l'endroit où il est né : une lame garde sa largeur.
  La tranche d'une planche, plus mince qu'une face, en a quand même une rangée ; une rainure plus fine qu'une face est oubliée. Si un bout de la pièce manque, Gobatix recommence, en ne tenant que
  les plus longues arêtes. En bas de la fenêtre : combien d'arêtes vives sont tenues. Essayez les recettes « engrenage » et « escalier ».
- **La symétrie** (0.961) : une pièce qui est son propre reflet n'est tissée qu'à moitié ; avec deux miroirs, au quart ; avec trois, au huitième. Le reste est son reflet, au point près, et une
  ligne d'arêtes court juste au milieu. « Auto » : Gobatix regarde lui-même, et garde la pièce entière si elle est mieux tissée ainsi. « Oui » : reflétée de gauche à droite, même si elle est mince
  (un casque, une lame) ou un peu différente d'un côté à l'autre. « Non » : jamais. Un bouton d'un seul côté se voit : ce miroir-là ne sert pas.
- **Nids d'abeille** (0.962, l'idée du créateur) : des alvéoles au lieu des carrés. Elles naissent en rangs, toutes avec le même bas, comme dans une ruche, puis poussent jusqu'à toucher leurs voisines.
  À plat, neuf sur dix sont des hexagones. Une alvéole s'arrête à une arête vive ; là où la peau tourne, elles se serrent ; quand deux bords opposés se rapprochent, l'hexagone devient un carré, puis un
  triangle. Une alvéole compte pour trois faces. À choisir pour les formes rondes, les pièces étroites, les statues : au même nombre de triangles, l'écart à la pièce est souvent de 40 à 60 % plus petit
  qu'avec des carrés (faces plates). « Suivre les formes » reste meilleur pour une pièce de mécanique, pour animer, et quand on courbe les arêtes. Le `.obj` garde les alvéoles entières. En ligne de
  commande : `gobatix --tisser PIECE 6000 SORTIE --nids`.
- **Tes traits** (0.963, avec les nids d'abeille, qui sont maintenant le choix de départ). « Pli » : trace sur la pièce ; aucune alvéole ne traverse le trait, des côtés passent dessus. « Serrer » :
  autour du trait, les alvéoles sont plus petites, à la largeur choisie ; à mettre là où la pièce pliera (un coude, un genou) ou demande du détail. « Ôter » : passe sur un trait. « Voir » : la souris
  tourne de nouveau ; le bouton droit tourne toujours. Avec la symétrie de la Forge, un trait se fait des deux côtés. Le `.gob` les garde. Dans une recette : `pli x y z x y z …`, `serrer largeur x y z …`.
- **La peau Hex** : le tissu porte la forme, le détail se dit en chiffres, un par point. Avec 6 000 faces, on voit 96 000 petits carrés, et le fichier `.peau` pèse une centaine de Ko. Il se
  rouvre dans Gobatix. Allumée, les autres fichiers (`.glb`, `.obj`…) s'écrivent avec tout ce détail ; éteinte, avec le tissu seul.
- **Montrer les pôles** : les sommets où se rejoignent trois faces (en or), ou cinq (en bleu). Moins il y en a, plus le tissu est calme.
- **Sans les creux** : la pièce comme si rien n'avait été creusé, ses fentes bouchées.
- **Courber les arêtes** (0.960) : une face n'est plus plate, ses bords suivent la peau. Une arête tient en huit chiffres hexadécimaux : le pas, le milieu, les quarts, les huitièmes, et
  le dernier qui dit s'il y a un doute. La carte graphique les déplie en dessinant, de près plus finement que de loin ; sans carte, le processeur donne la même image. Un casque de
  415 faces, écarté de la vraie peau de 1,34 point en moyenne à plat, ne l'est plus que de 0,39 courbé ; à 1 908 faces, 0,64 et 0,21. En bas de la fenêtre, Gobatix dit les deux.
  « Adaptés » reste à plat : ses faces suivent déjà le détail, les courber n'y gagnait rien. Les fichiers `.glb`, `.obj`… portent les faces à plat.

## Le Druide

Le menu Druide joue ses recettes : casque, épée, maison, dolmen, arbre… « Demander autre chose » lit une phrase : « un casque en or », « deux menhirs et une maison », « cinq
menhirs » (en cercle). Une recette est un texte ; la vôtre se joue aussi :

```
# un menhir
finesse 512
matiere granit
oeuf 128 90 128 34 92 26
creuser boule 150 170 160 20
matiere herbe
bloc 128 3 128 160 6 160
```

`gobatix --potion menhir.potion menhir` écrit `menhir.gob`, `menhir.png`, et dit ce qui cloche (un morceau en l'air, un objet qui bascule). Une IA peut donc écrire une recette, lire ce
jugement et se corriger. Tous les mots d'une recette : au début de `gobatix/potions.vtx`.

Il apprend aussi vos pièces : « apprends vase » garde celle que vous venez de sculpter (`vase.appris.gob`), « un vase » la ramène, « oublie vase » l'efface.

En bas de la fenêtre, il dit ce qu'il mesure : le temps d'un coup de pinceau, celui d'une vue.

## Pour les essais

```
gobatix - --mesurer                                combien d'images par seconde, ici
gobatix casque.gob --mesurer                       la même chose, sur un modèle ; et le tissu, par la carte et par le processeur : la même image ?
gobatix - --scenario gestes.txt carte              la souris et les touches rejouées (« brut » : par le processeur)
gobatix --comparer a.ppm b.ppm                     deux photos comparées
gobatix --tisser casque.gob 6000 casque            le tissu (casque.glb), sa peau (casque.peau), et ce que cela pèse
```
