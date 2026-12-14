# Le Druide et Maponos : conception (préparée la nuit du 14 au 15 décembre 2026)

Pour le créateur, à relire et à trancher avant d'écrire une ligne. Rien de ce qui suit n'est encore fait.

## 1. Les rôles (la décision du créateur, le 14 au soir)

> « Maponos est plutôt le conseiller. C'est le Druide qui fait le boulot. Maponos ne doit pas bosser ailleurs qu'avec
> le Druide, il doit former le Druide. Sinon le Druide ne sert plus à rien et ce serait le désordre. »

| Pièce | Ce qu'elle fait | Ce qu'elle ne fait jamais |
|---|---|---|
| **Maponos** | Le maître : un livre (maponos/maponos.txt) que le Druide lit. Savoirs avec leurs preuves, méthode, pièges, décisions du créateur, désirs, questions. | Parler à Taranis, au Vergobret, à Gutuater, au compilateur. Écrire l'ARN ou le cube. Se réécrire lui-même. |
| **Le Druide** | L'élève qui fait le travail : il mesure, juge, transmet (l'ARN du Vergobret, ses savoirs, son cube), et tient le cahier de ce que Maponos lui a appris. | Toucher l'ADN. Croire Maponos sans mesure. |
| **Le Vergobret, Gutuater** | Mesurent et décident la vitesse, dans le programme même (0.899). | Lire Maponos. |
| **Claude** | Écrit Maponos entre les sessions (l'héritage), d'après ce que le Druide a confirmé ou contredit. | Écrire dans le Druide. |

La règle d'or : **l'élève ne réécrit pas le livre du maître ; il note dans son cahier.** Maponos ne change que par
Claude ou le créateur. Le Druide garde, à côté, ce qu'il en pense, mesure à l'appui.

## 2. « Former le Druide » : trois choses concrètes

### 2.1 Le cahier du Druide (les leçons)
Chaque savoir de Maponos devient une **leçon** dans le cube du Druide (une fréquence à part, F_LECONS = 4105) :
la clé, l'état que dit Maponos, l'état que le Druide a mesuré, et le verdict.

| Verdict | Sens |
|---|---|
| inconnu | le Druide n'a rien pour la mesurer sur cette machine (pas encore) |
| vrai (confirmée) | sa mesure dit la même chose que Maponos |
| faux (contredite) | sa mesure dit le contraire : « ici, Maponos se trompe » |
| variable | ses mesures se contredisent (une machine qui change, une carte qui chauffe) |

C'est le désir `maponos_mesure` de Maponos, mais fait par le Druide, pas par Maponos. Aujourd'hui une seule leçon se
mesure (carte petite_boucle ↔ le gène « carte » du Vergobret). La 0.900 brancherait celles qui ont déjà leur mesure :

| Leçon de Maponos | Ce que le Druide lit pour la juger |
|---|---|
| carte petite_boucle | le gène « carte » du Vergobret (fait en 0.898) |
| carte grande_boucle | les images par seconde de Gergovie 2, carte contre processeur (le nemeton de gergovie2) |
| carte meme_image | les empreintes de la carte et du processeur (gergovie2 les écrit déjà) |
| carte page_lue_gardee | les pages « gardées » du bavard, et le temps d'image avec et sans |
| carte prisme | taranis_lourd avec et sans le prisme (section 14 de l'essai) |
| forge point_fixe | « la génération 3 est identique à son parent » (section 1) |

Les autres (le langage, la forge) restent « inconnu » au cahier : le Druide ne les mesure pas, il les cite.

### 2.2 La méthode devient la conduite du Druide
Les méthodes de Maponos ne sont pas des savoirs : ce sont des règles de conduite. Le Druide en suit déjà certaines,
d'autres sont à écrire :

| Méthode | Dans le Druide |
|---|---|
| mesurer | déjà : rien n'entre sans mesure |
| inconnu_faux | déjà : « rien à transmettre encore » tant que les savoirs ne penchent pas à trois contre un |
| empreinte | **à faire** : le Druide refuse de transmettre un savoir de vitesse si l'empreinte du programme a changé avec lui |
| corriger | **à faire** : une leçon contredite n'est pas cachée, elle est dite (le rapport, le parloir) |
| lire_le_bavard | plus tard (Ogmios) : le Druide lit le bavard de Taranis quand une mesure surprend |

### 2.3 Les questions deviennent des hypothèses à mesurer
Les questions ouvertes de Maponos entrent au cube du Druide comme **hypothèses** (inconnu, assumé), avec l'essai qui
les trancherait. Exemple : `premiere_image` (pourquoi 112 ms ?), et la nouvelle question de la 0.899 : pourquoi le
vol de Gergovie 2 a-t-il perdu du 1 % bas (300 → 80) ? L'essai 0.899a la tranche (A/B/C).

Les **désirs** n'entrent nulle part : le Druide les affiche, c'est tout. Les **pièges** serviront à Ogmios (le Druide
qui prévient dans l'éditeur), pas avant.

## 3. Ce que le Druide fait lui-même (son travail, pour la 1.0)

1. **Transmettre** (fait en 0.899 pour la carte) : « carte 0 ETAT » dans l'ARN du Vergobret. À généraliser à chaque
   gène qui penche nettement : lot, fondre, patience (Gutuater).
2. **Apprendre le seuil** (le désir `druide_apprend_le_seuil`) : aujourd'hui 4 096 tours, écrit en dur. Le Druide le
   déduirait des temps du Vergobret (les boucles mesurées des deux façons) et l'écrirait dans l'ARN (« seuil 0 N ») ;
   Taranis le lit déjà dans son état (s 110). Il faut d'abord des mesures de boucles de tailles variées : un petit
   programme de l'essai qui en joue de 64 à 65 536 tours.
3. **Le rapport** : une page « ce que je sais de cette machine », en Belnap, que Tarvos lira un jour.

## 4. Ce que je propose pour la 0.900 (un seul bloc, vérifiable)

1. Le cahier des leçons (F_LECONS) et les 6 leçons mesurables du tableau 2.1.
2. La méthode `empreinte` et `corriger` dans le Druide.
3. Les questions de Maponos en hypothèses du cube.
4. Le parloir : `demande lecons` (le cahier) à côté de `demande maponos`.
5. L'essai : la section 19 dit le cahier (confirmées, contredites, inconnues).

Le seuil appris (3.2) viendrait juste après, quand l'essai aura des boucles de toutes les tailles.

## 5. Questions pour le créateur (avant de commencer)

1. Le cahier des leçons dans le cube du Druide (une fréquence à lui), d'accord ? Ou dans un fichier à part ?
2. Une leçon contredite : le Druide le dit seulement (rapport, parloir), ou doit-il aussi l'écrire pour Claude (un
   fichier que je lirais au début de la session suivante, pour corriger Maponos) ?
3. La fusion Maponos-Druide, « un jour » : je garde Maponos en fichier lu par le Druide, pour que la fusion ne soit
   qu'un déplacement (le livre entre dans le Druide) sans rien casser. D'accord ?
