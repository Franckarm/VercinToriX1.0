# Vercintorix (vtx) 0.964

Un langage de programmation en français, écrit en lui-même. Il s'inspire de la biologie, de la physique et de la chimie : un programme
a un ADN, ses fonctions sont des molécules, la mémoire est un cube de couleurs, et la logique a quatre valeurs.

**Pour commencer : `COMMENCER.md`.** La référence du langage : `docs/vtx-langage.md`.
Tous droits réservés : voir `AUTEUR.md`.

## Un seul exécutable

`vtx` contient le compilateur, le code machine de Windows et de Linux, le lecteur d'ADN et l'atelier Ogmios. Il est écrit en vtx, il se
construit lui-même, et ne demande ni Rust, ni Python, ni assembleur.

```
vtx exemples128/roue.vtx                     jugé (ses exemples, ses promesses), forgé en code machine, lancé
vtx ranger exemples128/roue.vtx roue.adn     son ADN : ses mots, leurs témoins, son texte et ses modules
vtx roue.adn 70                              l'ADN se lance seul, ailleurs ; vérifié et réparé d'abord
vtx carte exemples128/roue.vtx               ce qu'est chaque fonction, ce qu'elle touche, qui l'appelle
vtx eprouver roue.adn 70                     ce qu'il rend, noté dans l'ADN ; « vtx eprouver roue.adn » le rejoue et le compare
vtx apprendre roue.adn                       ses souvenirs, gardés d'un lancement à l'autre
vtx pourquoi exemples128/remise.vtx          d'où vient ce qu'il montre, de ligne en ligne, jusqu'aux constantes et aux entrées
vtx comparer avant.vtx après.vtx             ce qui a changé, paragraphe par paragraphe (ni les noms, ni la place)
vtx formules exemples128/roue.vtx            la formule de chaque paragraphe, et sa place dans le cube selon Fischer
vtx construire .                             vtx refait vtx, jusqu'à ce que l'enfant soit identique à son parent
vtx aide                                     tous les verbes
```

## Ce que le langage a de particulier

- **Quatre valeurs** : inconnu (personne n'a regardé), faux, vrai, variable (les témoins se contredisent). `selon` traite les quatre cas.
  Un flottant porte aussi son état : 0/0 est une contradiction, pas un nombre.
- **128 bits** (Lugus) : l'entier, le flottant quaternaire et le point de matière `#RRGGBB` tiennent chacun dans un mot. `dunon;` en tête
  d'un programme ramène l'entier à 64 bits, pour le graphique.
- **Le cube** : la mémoire est faite d'étages et de cubes ; une adresse est une couleur. Un cube se nomme (`cube relief @2;`), se range sur
  le disque avec son anti-cube et son ombre, et se répare.
- **Ce qu'un programme dit de lui-même est vérifié** : `exemple aire(1.0) == pi();` est rejoué avant chaque forge ; `touche rien` promet
  qu'une fonction ne touche ni la mémoire ni le monde ; `exige` et `garantit` sont des contrats ; les unités physiques sont contrôlées.
- **Les réactions** : chaque ligne est un atome, chaque `->` une liaison ; l'ordre des lignes ne compte pas, et ce qui peut réagir ensemble
  part sur plusieurs cœurs.
- **La carte graphique** : `taranis;` en tête d'un programme `dunon;` envoie à la carte les boucles qui peuvent y aller, en noyaux écrits
  par le compilateur (Windows, Vulkan).
- **L'ADN** : trois témoins (la signature, l'ombre, les neutrons) voient ce qui s'est abîmé et le réparent, pour 6 % de place environ.
- **Un programme se surveille** : il se relit avant de partir et à la fin (un seul bit changé, et il ne part pas), une récursion sans
  fin s'arrête et dit sa ligne, un ADN sait ce qu'il doit rendre et le dit quand cela change.
- **Une valeur se montre comme elle s'écrit** : `[1, 2]`, `Point { x: 1.0, y: inconnu }`, `gomme` ; ce qui n'a jamais été posé se voit.
- **Les erreurs parlent** : la ligne du bon fichier, ce qui ne va pas, et le nom le plus proche (« vouliez-vous dire … ? »).

`exemples128/LISEZMOI.md` présente une cinquantaine de programmes.

## Et la machine Rust ?

Depuis la 0.940, plus rien ne l'attend pour se servir de vtx. `vtx-rs` et `vtx128.py` restent les témoins : les vérifications
comparent, mot pour mot, ce que vtx dit de lui-même à ce qu'ils disent. Le pas à pas est dans Ogmios.

## Ce que contient le paquet

| Dossier | Contenu |
|---|---|
| `graine/` | `vtx_graine.exe` : vtx, forgé par vtx, le père du premier essai |
| `vtxc/` | `vtx.vtx` (l'outil), `vtxc128.vtx` (le compilateur), `prelude.vtx`, `runtime_x64.vtx` |
| `forge/` | `construire.vtx` (vtx refait par vtx), `assembleur.vtx`, les routines du code machine (`x64/`) |
| `chimie/`, `lugus/` | le lecteur d'ADN ; la machine des mots de 128 bits, écrite en vtx |
| `ogmios/`, `sucellos/`, `gobatix/` | l'atelier ; la boîte à outils d'interface ; le modeleur (son guide : `gobatix/LISEZMOI.md`), sa toile et ses recettes |
| `belenos/`, `taranis/`, `vergobret/`, `gutuater/`, `druide/` | le graphique, la carte graphique, et les agents qui règlent les programmes |
| `bibliotheque/`, `maths/` | les modules à importer ; les constantes mathématiques |
| `exemples128/`, `exemples/`, `exemples64/`, `jeu3/`, `feu/`, `mesures/` | des programmes à lire et à lancer |
| `vtx-rs/`, `vtx128.py`, `spu128/` | la machine Rust et le compilateur de référence en Python : les témoins |
| `docs/` | la référence, le carnet (l'histoire et les décisions), les réactions et l'ADN, la chimie, la carte des rôles |

Les tests sont passés avant chaque livraison ; ils restent dans le dépôt.
