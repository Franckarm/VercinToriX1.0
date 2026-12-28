# La grammaire propre à Vercintorix

*Proposée le 24 décembre 2026, faite le même jour dans la 0.944. Ce document dit pourquoi elle est ainsi ; la règle exacte de chaque phrase
est dans `docs/vtx-langage.md`, section 35.*

**La demande du créateur**, après la 0.943 : « du coup, VTX est un clone de Rust… comment devrait-on avoir son propre modèle de grammaire,
faire de VercinToriX un langage bien à lui ? » Puis : « avoir un modèle moins sensible à la casse ? voire pas ? », et « c'est surtout
l'écriture qui me fait de la peine ».

## 1. Le constat

Le fond de vtx est à lui : quatre valeurs, réactions, `supposons`, `pourquoi`, unités, ADN et ARN, cubes. Son écriture de tous les jours ne
l'était pas. Compté dans les exemples de Lugus, le Druide, Ogmios et les deux compilateurs en vtx :

| Mots venus d'ailleurs | Fois | Mots à vtx | Fois |
|---|---|---|---|
| `si` | 4 599 | `selon` | 57 |
| `soit` | 4 171 | `fusion` | 22 |
| `fonction` | 1 398 | `reaction` | 19 |
| `pour` | 926 | `supposons` | 18 |
| `tantque` | 522 | `exige`, `garantit` | 17 |

vtx se pensait en quatre valeurs et s'écrivait en Rust traduit. La 0.943 avait creusé cet écart : elle était mesurée contre Rust.

## 2. Le principe

Une grammaire est à soi quand elle pose sa propre question. Rust demande : « à qui appartient cette valeur ? ». vtx demande : **« que
sait-on, qui l'a dit, et que fait-on quand on ne sait pas ? »**. Chaque phrase doit y répondre.

## 3. Quatre phrases

| Phrase | Écriture | Ce qu'elle a de propre |
|---|---|---|
| **Dire** | `attaque est vue d'après "le guetteur du nord"` | un témoignage s'ajoute, il n'efface pas ; deux témoins contraires donnent variable ; le témoin est gardé |
| **Changer** | `decision devient "on dort"` | séparé de « est » : on voit à la lecture ce qui est su et ce qui bouge |
| **Transformer** | `decision -> majuscules -> afficher` | la flèche des réactions, partout ; la matière passe de gauche à droite |
| **Demander** | `attaque ? { vrai : … faux : … inconnu : … variable : … }` | oublier une des quatre réponses est une faute, dite à la ligne |

`supposons … parmi … retenir` entre tel quel ; `pourquoi x` devient une phrase du langage, et plus seulement une commande.

```
fonction ordre(vue: logique, ouie: logique): texte :
    attaque est vue  d'après "le guetteur du nord"
    attaque est ouie d'après "le guetteur du sud"
    rend attaque ?
        vrai     : "aux remparts"
        faux     : "on dort"
        inconnu  : "on envoie un éclaireur"
        variable : "on réunit le conseil"

ordre(vrai, faux) -> majuscules -> afficher
```

## 4. Ce qui a été tranché

1. **`est` sur un nombre** : il se dit une fois, ensuite `devient`. Seul un logique reçoit plusieurs témoins.
2. **Le prix du témoin** : gardé seulement là où `d'après` est écrit.
3. **La casse** ne compte plus : `Attaque`, `attaque` et `ATTAQUE` sont le même mot. Un type et une variable peuvent porter le même mot : leur
   place les distingue. Deux noms qui ne diffèrent que par là (`H` et `h`) restent deux noms s'ils sont écrits exactement ; une troisième
   écriture est refusée, avec les deux. Ainsi aucun programme d'avant ne change, et rien n'est confondu en silence. Les textes entre
   guillemets ne changent pas.
4. **Les accents** : un mot inconnu est lu sans eux, si un seul mot connu lui ressemble. `ou` et `où` ne se mêlent pas.
5. **`;`** : la fin de la ligne suffit, partout.
6. **Les accolades** : le retrait fait le bloc, après `:` ou `?`. Une ligne mal alignée est refusée, jamais devinée. Python a montré que cela
   se lit bien ; ce qui est à vtx, c'est la question en retrait, avec ses quatre réponses exigées. Les accolades restent permises.
7. **Les tournures courantes** : `pour i de 1 à 5`, `répéter 3 fois`, `tant que`, `si … alors … sinon …`. Trouvées en écrivant une trentaine de
   petits programmes comme le ferait quelqu'un qui débute, et en gardant celles qui ne se lisent que d'une façon.
8. **Les fautes de frappe** : le compilateur propose (« vouliez-vous dire… ») et s'arrête. `vtx corriger` corrige, garde l'original, et le
   Druide retient ce qui a marché. Deviner en silence serait un piège.

## 5. Ce qu'il ne faut pas faire

- **Changer les mots sans changer le sens.** Des mots gaulois sur la grammaire de Rust feraient un déguisement. Les noms gaulois restent aux
  pièces (Lugus, Druide, Ogmios).
- **Imiter le français libre.** Une phrase qui se lit de deux façons ne se vérifie plus, et les deux compilateurs ne donneraient plus les
  mêmes mots. Peu de phrases, toujours la même forme.
- **Tout jeter.** `si`, `pour` et le calcul ordinaire restent : pour compter, il n'y a pas de doute à traiter. L'ancienne écriture continue de
  marcher.
- **Se dire seul au monde.** Les idées ont des parentes : Prolog et Datalog pour les faits, Bloom et les LVars pour ce qui s'ajoute sans
  effacer, F# et Elixir pour la flèche, Inform 7 pour la phrase. À ma connaissance, aucun ne réunit les quatre valeurs, le témoin gardé et
  les quatre réponses exigées.

## 6. Les manques, à la façon de vtx

| Besoin | Rust | vtx | Version |
|---|---|---|---|
| plusieurs types acceptés | `trait`, `impl` | **l'affinité**, comme la clé et la serrure d'une enzyme : `fonction tracer(x avec surface, nom)` prend tout ce qui a une surface et un nom, sans rien déclarer | après l'optimisation |
| une valeur de plusieurs formes | `enum` à données | **la forme** : `forme Figure { cercle(rayon) ; rectangle(l, h) }`, lue par `?`, tous les cas exigés | après l'optimisation |
| une erreur qui remonte | `?` | **le doute se propage seul** : une valeur inconnue traverse la flèche, on la traite au bout, par `sinon` ou par `?` | après l'optimisation |
| égalité, copie, opérateurs | `derive`, `impl Add` | rien à inventer : on les fait, simplement | après l'optimisation |
| ensembles, files, JSON, petits entiers, avertissements | | | après l'optimisation |
| des fils et des canaux | `spawn`, `channel` | **les réactions** : ce qui n'est pas lié se fait ensemble | à mesurer |

Puis l'optimisation avec le Druide, Sucellos et Ogmios. Ogmios s'écrira dans cette grammaire : ce sera sa vraie épreuve.

## 7. Le « no code » : une seconde vue, pas un second langage

Les quatre phrases ont une forme fixe : chacune peut se dessiner. Un fait est une carte avec ses témoins, une flèche est un fil, une question
est un carrefour à quatre sorties. La paillasse d'Ogmios faisait déjà cela pour les réactions, dans les deux sens (déplacer une case réécrivait
la ligne). Le programme reste le texte ; le dessin en est une vue.

**La limite** : le no code marche bien pour assembler et mal pour calculer. Une formule ou un tri se dessinent en un plat de fils. D'où trois
portes sur le même programme : le dessin, les phrases, le code. L'IA générative, plus tard, en ouvrirait une quatrième : dire ce qu'on veut, et
relire les phrases qu'elle propose avant d'accepter.

## 8. La suite : dire ce qui est toujours vrai (décidé le 28 décembre 2026, à faire après la 0.960)

Le constat du créateur : hors du doute, un programme vtx se lit encore comme du Python en français. Il manque deux verbes et une réponse.

| | Ce qu'il dit | Écriture |
|---|---|---|
| `est` | on le sait, une fois | existe |
| `devient` | cela change | existe |
| **`vaut`** | c'est toujours vrai : cela suit tout seul | `aire vaut largeur * hauteur` |
| **`quand`** | on agit au moment où on l'apprend | `quand aire > 20 : …`, `quand attaque devient variable : …` |
| **`les deux`** | la réponse à « variable » : les paragraphes `vrai` et `faux` s'ouvrent ensemble | `variable : les deux` |

**`les deux`** (l'idée du créateur : « permettre l'ouverture simultanée de deux paragraphes, donc deux cases ») :
1. chaque paragraphe travaille sur sa copie des valeurs, sans voir l'autre ;
2. à la fin on les rejoint : ce sur quoi ils s'accordent est acquis, ce qui diffère reste double (« 100 ou 10 ») ;
3. le doute reste ouvert jusqu'à ce qu'on tranche. Avec `vaut`, il se referme seul :

```
troupes vaut attaque ? { vrai : 100, faux : 10, inconnu : 40, variable : les deux }
attaque devient vrai              // tranché : troupes passe à 100
```

**Les règles à tenir**
- `quand` : dans le même paragraphe que ce qu'il surveille, sinon une ligne en déclenche une autre, loin, sans qu'on le voie. Une chaîne de `quand` qui
  tourne en rond est refusée à la compilation.
- `vaut` : le compilateur sait où chaque valeur change, il n'y a rien à surveiller pendant que le programme tourne.
- `les deux` : rien ne sort (écran, fichier) tant que les deux sont ouverts ; une limite au nombre de questions laissées doubles (dix à la suite : mille
  versions), et un refus clair au-delà.
- `pourquoi aire` répond par la formule ; `pourquoi troupes`, par les deux paragraphes et leurs témoins.
- La paillasse les montre : `vaut` est un fil, `quand` une case qui s'allume, `les deux` deux cases allumées côte à côte.

**Les parentés, à dire** : les tableurs pour `vaut` ; la programmation réactive pour `quand` ; les valeurs à facettes et l'exécution symbolique, dans la
recherche, pour `les deux`. À vérifier avant d'écrire : qu'aucun langage courant ne réunit les trois avec le témoin gardé.

**Où en est l'ébauche (branche `vtx-suite`, 28 décembre)** : `vaut` et `quand` marchent (`tests/vivre/`), et les programmes d'avant gardent leurs mots.
- `aire vaut E` : la formule devient une fonction de ce dont elle dépend ; lire `aire` l'appelle. Elle est donc juste même quand un tableau ou un champ change
  dans une fonction (`total vaut somme(prix)`, puis `ajouter(prix, 6)`). `pourquoi` remonte de formule en formule.
- `quand C : …` : après chaque phrase qui change une des variables de C, le compilateur écrit la question, et le bloc si C vient de devenir vraie. Ailleurs, rien.
  `quand x change : …` : à chaque nouvelle valeur. Un « quand » ne se déclenche pas lui-même ; deux qui se déclenchent en rond sont refusés, avec leurs lignes.
- Reste : `arrêter` dans un `quand` (il sort aujourd'hui de la boucle où il est recopié), les boucles sur plusieurs cœurs, une réaction, Ogmios, le dictionnaire,
  `vtx corriger`.

**Comment `les deux` se fera.** Une formule qui a un « variable : les deux » sur `attaque` est double en `attaque`. La valeur double ne se range nulle part : là où on lit la
formule, si `attaque` est variable, on la calcule deux fois, comme si `attaque` était vrai, puis faux. Une formule faite d'une formule double l'est aussi.
| Où on la lit | Les deux calculs s'accordent | Ils diffèrent |
|---|---|---|
| `afficher cout` | la valeur | « 300 ou 30 » |
| `cout + 1`, `si cout > 100` | la valeur | le programme s'arrête et dit la ligne : attaque est variable, demandez |
| `cout sinon 0`, `cout ? { vrai(v) : … variable(a, b) : … }` | la valeur | ce que l'on a prévu |
| `quand cout > 100` | se déclenche si c'est vrai des deux côtés | attend |
Trois variables doubles au plus dans une formule (huit calculs). Dans une phrase (`variable : les deux` après `troupes devient 100`), les deux paragraphes travaillent sur des
copies ; ce qui diffère à la fin, si ce n'est pas un logique, est refusé : « dites-le avec vaut ».

**Ce qui existe déjà et servira** : le journal des hypothèses (`supposons` défait ce qu'une lecture a écrit), les réactions (ce qui n'est pas lié se fait
ensemble), le témoin gardé.

## 9. Ce qu'il reste à juger

Dix programmes réécrits à la main tournent comme avant, presque sans accolades ni point-virgule. C'est Claude qui les a écrits : **le créateur n'a pas
encore écrit le sien.** Les mots qui sonnent faux se verront là, et se changent tant que la 1.0 n'est pas figée.
