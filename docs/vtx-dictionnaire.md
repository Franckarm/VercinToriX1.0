# Le dictionnaire de vtx (0.960)

Le français est la langue de Vercintorix : le compilateur ne lit que lui. Quand on le lui demande, le Druide dit un programme en anglais ou en norvégien, sur une
feuille à part ; l'original ne change pas.

- Dans Ogmios, au Druide : « traduis en norvégien », « traduis en anglais », « traduis en français ».
- En ligne de commande : `vtx traduire PROG.vtx norvégien` écrit `PROG.norsk.vtx` ; `vtx traduire PROG.norsk.vtx` la remet en français (`PROG.francais.vtx`).
- `vtx dictionnaire` montre cette table, `vtx dictionnaire afficher` un mot.

**Un mot pour un mot.** Les textes entre guillemets et les remarques ne changent pas. Un nom du programme qui est un mot de l'autre langue prend un « _ » (`sum`
devient `sum_` en anglais) et le rend au retour. Rien ne se perd : tous les programmes du dépôt, à l'aller et au retour, redeviennent les mêmes.

**À relire par quelqu'un dont c'est la langue.** *Til en norsk leser :* Claude a choisi ces mots ; certains sonnent peut-être faux. Pour en changer un : sa ligne dans
`druide/dictionnaire.vtx`, puis `python3 tests/test_dictionnaire.py --refaire`. Deux mots français ne peuvent pas donner le même mot.

<!-- la table -->

## Les tournures de plusieurs mots

| français | English | norsk |
|---|---|---|
| `jusqu'à ce que` | `up until` | `helt til` |
| `tant que` | `as long as` | `så lenge` |
| `d'après` | `according to` | `ifølge` |
| `n'est pas` | `is not` | `er ikke` |
| `touche lecture` | `touches reading` | `rører lesing` |
| `touche mémoire` | `touches memory` | `rører minne` |
| `touche monde` | `touches world` | `rører verden` |
| `jusqu'à` | `until` | `inntil` |
| `en segments` | `in segments` | `i segmenter` |
| `en bandes` | `in bands` | `i bånd` |
| `touche rien` | `touches nothing` | `rører ingenting` |
| `les deux` | `both` | `begge` |
| `écoute le clavier` | `listens to the keyboard` | `lytter til tastaturet` |
| `écoute toutes les` | `listens every` | `lytter hver` |
| `se tait` | `goes quiet` | `tier stille` |

## La phrase

| français | English | norsk |
|---|---|---|
| `soit` | `let` | `la` |
| `est` | `is` | `er` |
| `devient` | `becomes` | `blir` |
| `vaut` | `equals` | `tilsvarer` |
| `quand` | `when` | `når` |
| `change` | `changes` | `endres` |
| `écoute` | `listens` | `lytter` |
| `parle` | `speaks` | `snakker` |
| `ensemble` | `together` | `sammen` |
| `si` | `if` | `hvis` |
| `sinon` | `else` | `ellers` |
| `alors` | `then` | `så` |
| `pour` | `for` | `for` |
| `chaque` | `each` | `hver` |
| `dans` | `in` | `blant` |
| `de` | `from` | `fra` |
| `à` | `to` | `til` |
| `par` | `by` | `med` |
| `tantque` | `while` | `mens` |
| `répéter` | `repeat` | `gjenta` |
| `fois` | `times` | `ganger` |
| `faire` | `do` | `gjør` |
| `fin` | `end` | `slutt` |
| `selon` | `match` | `velg` |
| `autre` | `otherwise` | `annet` |
| `arrêter` | `stop` | `stopp` |
| `continuer` | `continue` | `fortsett` |
| `et` | `and` | `og` |
| `ou` | `or` | `eller` |
| `non` | `not` | `ikke` |

## Les définitions

| français | English | norsk |
|---|---|---|
| `fonction` | `function` | `funksjon` |
| `rend` | `gives` | `gir` |
| `retour` | `return` | `returner` |
| `structure` | `structure` | `struktur` |
| `enumeration` | `enumeration` | `opplisting` |
| `forme` | `shape` | `form` |
| `constante` | `constant` | `konstant` |
| `donnees` | `data` | `data` |
| `tableau` | `array` | `tabell` |
| `type` | `type` | `type` |
| `importer` | `import` | `importer` |
| `comme` | `as` | `som` |
| `reaction` | `reaction` | `reaksjon` |
| `exige` | `requires` | `krever` |
| `garantit` | `ensures` | `garanterer` |
| `exemple` | `example` | `eksempel` |
| `essayer` | `try` | `prøv` |
| `echouer` | `fail` | `feil` |
| `refuser` | `refuse` | `nekt` |
| `nouveau` | `new` | `ny` |
| `cumulant` | `accumulating` | `samlende` |
| `cube` | `cube` | `kube` |
| `frequence` | `frequency` | `frekvens` |
| `region` | `region` | `region` |

## Ce que l'on sait

| français | English | norsk |
|---|---|---|
| `vrai` | `true` | `sann` |
| `faux` | `false` | `usann` |
| `inconnu` | `unknown` | `ukjent` |
| `variable` | `variable` | `variabel` |
| `nul` | `null` | `null` |
| `pourquoi` | `why` | `hvorfor` |
| `supposons` | `suppose` | `anta` |
| `parmi` | `among` | `iblant` |
| `hypothese` | `hypothesis` | `hypotese` |
| `annuler` | `undo` | `angre` |
| `valider` | `commit` | `godkjenn` |
| `retenir` | `keep` | `behold` |
| `noter` | `note` | `noter` |
| `ecarter` | `discard` | `forkast` |
| `affirmer` | `affirm` | `påstå` |
| `confirmer` | `confirm` | `bekreft` |
| `nier` | `deny` | `benekt` |
| `savoir` | `known` | `vite` |
| `nommer` | `name` | `navngi` |
| `fusion` | `fusion` | `fusjon` |
| `anti` | `anti` | `anti` |
| `temoins` | `witnesses` | `vitner` |
| `est_su` | `is_known` | `er_kjent` |
| `etat` | `state` | `tilstand` |

## Les sortes de valeurs

| français | English | norsk |
|---|---|---|
| `entier` | `integer` | `heltall` |
| `flottant` | `float` | `flyttall` |
| `logique` | `logic` | `logikk` |
| `texte` | `text` | `tekst` |
| `nombre` | `number` | `tall` |
| `relatif` | `signed` | `relativ` |
| `long` | `long` | `lang` |
| `point` | `point` | `punkt` |

## Écrire, lire

| français | English | norsk |
|---|---|---|
| `afficher` | `show` | `vis` |
| `ecrire` | `write` | `skriv` |
| `demander` | `ask` | `spør` |
| `lire_ligne` | `read_line` | `les_linje` |
| `lire_car` | `read_char` | `les_tegn` |
| `ecrire_car` | `write_char` | `skriv_tegn` |
| `ecrire_texte` | `write_text` | `skriv_tekst` |
| `ecrire_nombre` | `write_number` | `skriv_tall` |
| `lire_fichier` | `read_file` | `les_fil` |
| `ecrire_fichier` | `write_file` | `skriv_fil` |
| `fichier_present` | `file_exists` | `fil_finnes` |
| `dossier_present` | `folder_exists` | `mappe_finnes` |
| `lister_dossier` | `list_folder` | `list_mappe` |
| `ouvrir_lecture` | `open_reading` | `åpne_lesing` |
| `ouvrir_ecriture` | `open_writing` | `åpne_skriving` |
| `fermer` | `close` | `lukk` |
| `fin_de` | `end_of` | `slutt_på` |
| `argument` | `argument` | `argument` |
| `nombre_arguments` | `argument_count` | `antall_argumenter` |
| `environnement` | `environment` | `miljø` |
| `systeme` | `system` | `system` |
| `lancer` | `run` | `kjør` |
| `quitter` | `exit` | `avslutt` |

## Les listes

| français | English | norsk |
|---|---|---|
| `longueur` | `length` | `lengde` |
| `ajouter` | `append` | `legg_til` |
| `retirer` | `pop` | `ta_ut` |
| `inserer` | `insert` | `sett_inn` |
| `enlever` | `remove` | `fjern` |
| `vider` | `clear` | `tøm` |
| `premier` | `first` | `første` |
| `dernier` | `last` | `siste` |
| `contient` | `contains` | `inneholder` |
| `indice` | `index` | `indeks` |
| `combien` | `count` | `antall` |
| `copie` | `copy` | `kopi` |
| `le_meme` | `same_object` | `samme_objekt` |
| `tranche` | `slice` | `utsnitt` |
| `concatener` | `concat` | `sett_sammen` |
| `prolonger` | `extend` | `forleng` |
| `remplir` | `fill` | `fyll` |
| `echanger` | `swap` | `bytt` |
| `inverser` | `reverse` | `snu` |
| `trier` | `sort` | `sorter` |
| `trier_par` | `sort_by` | `sorter_etter` |
| `trier_avec` | `sort_with` | `sorter_med` |
| `trier_decroissant` | `sort_descending` | `sorter_synkende` |
| `est_trie` | `is_sorted` | `er_sortert` |
| `sans_doublons` | `unique` | `uten_duplikater` |
| `aplatir` | `flatten` | `flat_ut` |
| `paquets` | `chunks` | `pakker` |
| `fenetres` | `windows` | `vinduer` |
| `separer` | `split_at` | `skill` |
| `zipper` | `zip` | `sett_i_par` |
| `intervalle` | `range` | `intervall` |
| `intervalle_pas` | `range_step` | `intervall_steg` |
| `filtrer` | `filter` | `filtrer` |
| `transformer` | `map` | `omform` |
| `plier` | `fold` | `fold` |
| `pour_chacun` | `for_each` | `for_alle` |
| `garder_si` | `keep_if` | `behold_hvis` |
| `trouver_si` | `find_if` | `finn_hvis` |
| `compter_si` | `count_if` | `tell_hvis` |
| `rang_si` | `index_if` | `indeks_hvis` |
| `tous` | `all` | `alle` |
| `aucun` | `none` | `ingen` |
| `au_moins_un` | `any` | `minst_en` |
| `somme` | `sum` | `sum` |
| `produit` | `product` | `produkt` |
| `moyenne` | `average` | `gjennomsnitt` |
| `mediane` | `median` | `median` |
| `cumul` | `running_sum` | `løpende_sum` |
| `maximum` | `maximum` | `maksimum` |
| `minimum` | `minimum` | `minimum` |

## Les dictionnaires

| français | English | norsk |
|---|---|---|
| `dico` | `dictionary` | `ordbok` |
| `dico_ouvert` | `open_dictionary` | `åpen_ordbok` |
| `dico_nombres` | `number_dictionary` | `tallordbok` |
| `dico_nombres_ouvert` | `open_number_dictionary` | `åpen_tallordbok` |
| `ranger` | `store` | `lagre` |
| `trouver` | `find` | `finn` |
| `existe` | `exists` | `finnes` |
| `cles` | `keys` | `nøkler` |
| `valeurs` | `values` | `verdier` |

## Les textes

| français | English | norsk |
|---|---|---|
| `assembler` | `join` | `føy_sammen` |
| `decouper` | `split` | `del_opp` |
| `remplacer` | `replace` | `erstatt` |
| `remplacer_premier` | `replace_first` | `erstatt_første` |
| `majuscules` | `uppercase` | `store_bokstaver` |
| `minuscules` | `lowercase` | `små_bokstaver` |
| `nettoyer` | `trim` | `trim` |
| `rogner_debut` | `trim_start` | `trim_start` |
| `rogner_fin` | `trim_end` | `trim_slutt` |
| `sous_texte` | `substring` | `deltekst` |
| `contient_texte` | `contains_text` | `inneholder_tekst` |
| `commence_par` | `starts_with` | `begynner_med` |
| `finit_par` | `ends_with` | `slutter_med` |
| `position` | `position` | `posisjon` |
| `position_derniere` | `last_position` | `siste_posisjon` |
| `car` | `char_at` | `tegn` |
| `car_texte` | `char_text` | `tegn_tekst` |
| `texte_neuf` | `new_text` | `ny_tekst` |
| `changer_car` | `set_char` | `endre_tegn` |
| `caracteres` | `characters` | `alle_tegn` |
| `lignes` | `lines` | `linjer` |
| `mots` | `words` | `ord` |
| `couper_en_deux` | `split_in_two` | `del_i_to` |
| `completer_gauche` | `pad_left` | `fyll_venstre` |
| `completer_droite` | `pad_right` | `fyll_høyre` |
| `formater` | `format` | `formater` |
| `inverser_texte` | `reverse_text` | `snu_tekst` |
| `texte_base` | `text_in_base` | `tekst_i_base` |
| `lire_base` | `read_base` | `les_base` |
| `lire_flottant` | `read_float` | `les_flyttall` |
| `est_vide` | `is_empty` | `er_tom` |
| `est_chiffre` | `is_digit` | `er_siffer` |
| `est_lettre` | `is_letter` | `er_bokstav` |
| `est_majuscule` | `is_uppercase` | `er_stor_bokstav` |
| `est_minuscule` | `is_lowercase` | `er_liten_bokstav` |
| `est_espace` | `is_space` | `er_mellomrom` |

## Les nombres

| français | English | norsk |
|---|---|---|
| `abs` | `abs` | `abs` |
| `min` | `min` | `min` |
| `max` | `max` | `maks` |
| `borne` | `clamp` | `begrens` |
| `entre` | `between` | `mellom` |
| `signe` | `sign` | `fortegn` |
| `arrondi` | `round` | `avrund` |
| `plancher` | `floor` | `gulv` |
| `plafond` | `ceil` | `tak` |
| `decimales` | `decimals` | `desimaler` |
| `racine` | `sqrt` | `kvadratrot` |
| `racine_cubique` | `cbrt` | `kubikkrot` |
| `racine_entiere` | `integer_sqrt` | `heltallsrot` |
| `carre` | `square` | `kvadrat` |
| `puissance` | `power` | `potens` |
| `puissance_entiere` | `integer_power` | `heltallspotens` |
| `exponentielle` | `exp` | `eksponential` |
| `logarithme` | `log` | `logaritme` |
| `logarithme2` | `log2` | `logaritme2` |
| `logarithme10` | `log10` | `logaritme10` |
| `sinus` | `sin` | `sinus` |
| `cosinus` | `cos` | `cosinus` |
| `tangente` | `tan` | `tangens` |
| `arcsinus` | `asin` | `arcsinus` |
| `arccosinus` | `acos` | `arccosinus` |
| `arctangente` | `atan` | `arctangens` |
| `arctangente2` | `atan2` | `arctangens2` |
| `pi` | `pi` | `pi` |
| `vers_degres` | `to_degrees` | `til_grader` |
| `vers_radians` | `to_radians` | `til_radianer` |
| `hypotenuse` | `hypotenuse` | `hypotenus` |
| `reste` | `remainder` | `rest` |
| `pgcd` | `gcd` | `sff` |
| `ppcm` | `lcm` | `mfm` |
| `factorielle` | `factorial` | `fakultet` |
| `combinaisons` | `combinations` | `kombinasjoner` |
| `permutations` | `permutations` | `permutasjoner` |
| `est_pair` | `is_even` | `er_partall` |
| `est_impair` | `is_odd` | `er_oddetall` |
| `est_premier` | `is_prime` | `er_primtall` |
| `est_nul` | `is_null` | `er_null` |
| `est_entier` | `is_integer` | `er_heltall` |
| `est_negatif` | `is_negative` | `er_negativ` |
| `est_positif` | `is_positive` | `er_positiv` |
| `interpoler` | `lerp` | `interpoler` |
| `bits` | `bits` | `biter` |
| `nb_bits` | `bit_count` | `antall_biter` |
| `octet` | `byte` | `byte` |

## Le hasard

| français | English | norsk |
|---|---|---|
| `hasard` | `random` | `tilfeldig` |
| `hasard_entre` | `random_between` | `tilfeldig_mellom` |
| `hasard_flottant` | `random_float` | `tilfeldig_flyttall` |
| `graine` | `seed` | `frø` |
| `bruit` | `noise` | `støy` |
| `piocher` | `pick` | `trekk` |
| `piocher_plusieurs` | `pick_several` | `trekk_flere` |
| `brasser` | `shuffle` | `stokk` |
| `pile_ou_face` | `coin_flip` | `mynt_eller_krone` |

## Le temps

| français | English | norsk |
|---|---|---|
| `horloge` | `clock` | `klokke` |
| `horloge_us` | `clock_us` | `klokke_us` |
| `maintenant` | `now` | `nå` |
| `dormir` | `sleep` | `sov` |
| `attendre` | `wait` | `vent` |
| `heure_locale` | `local_time` | `lokal_tid` |
| `date_texte` | `date_text` | `dato_tekst` |
| `date_annee` | `date_year` | `dato_år` |
| `date_mois` | `date_month` | `dato_måned` |
| `date_jour` | `date_day` | `dato_dag` |
| `date_jour_semaine` | `date_weekday` | `dato_ukedag` |
| `date_heure` | `date_hour` | `dato_time` |
| `date_minute` | `date_minute` | `dato_minutt` |
| `date_seconde` | `date_second` | `dato_sekund` |

## L'image

| français | English | norsk |
|---|---|---|
| `ecran` | `screen` | `skjerm` |
| `presenter` | `present` | `presenter` |
| `cadence` | `frame_rate` | `bildefrekvens` |
| `titre_fenetre` | `window_title` | `vindustittel` |
| `pixel` | `pixel` | `piksel` |
| `trait` | `line` | `strek` |
| `disque` | `disc` | `skive` |
| `rectangle` | `rectangle` | `rektangel` |
| `triangle` | `triangle` | `trekant` |
| `rgb` | `rgb` | `rgb` |
| `melange` | `mix` | `blanding` |
| `largeur_texte` | `text_width` | `tekstbredde` |
| `texte_image` | `draw_text` | `tegn_opp_tekst` |
| `souris` | `mouse` | `mus` |
| `souris_x` | `mouse_x` | `mus_x` |
| `souris_y` | `mouse_y` | `mus_y` |
| `souris_boutons` | `mouse_buttons` | `museknapper` |
| `molette` | `mouse_wheel` | `musehjul` |
| `touche` | `key` | `tast` |
| `appuyee` | `pressed` | `trykket` |
| `touche_haut` | `key_up` | `tast_opp` |
| `touche_bas` | `key_down` | `tast_ned` |
| `touche_gauche` | `key_left` | `tast_venstre` |
| `touche_droite` | `key_right` | `tast_høyre` |
| `touche_entree` | `key_enter` | `tast_enter` |
| `touche_espace` | `key_space` | `tast_mellomrom` |
| `touche_echap` | `key_escape` | `tast_escape` |

## L'espace, le cube, la carte

| français | English | norsk |
|---|---|---|
| `distance` | `distance` | `avstand` |
| `norme` | `norm` | `norm` |
| `normaliser` | `normalize` | `normaliser` |
| `vecteur` | `vector` | `vektor` |
| `produit_scalaire` | `dot_product` | `skalarprodukt` |
| `produit_vectoriel` | `cross_product` | `kryssprodukt` |
| `milieu` | `middle` | `midtpunkt` |
| `centre` | `centre` | `sentrum` |
| `voisin` | `neighbour` | `nabo` |
| `ecart` | `gap` | `avvik` |
| `poids` | `weight` | `vekt` |
| `jeter_cube` | `drop_cube` | `kast_kube` |
| `ranger_cube` | `save_cube` | `lagre_kube` |
| `sauver_bloc` | `save_block` | `lagre_blokk` |
| `charger_bloc` | `load_block` | `last_blokk` |
| `cube_adresse` | `cube_address` | `kubeadresse` |
| `carte_ouverte` | `card_open` | `kort_åpent` |
| `carte_lit` | `card_reads` | `kort_leser` |
| `carte_ecrit` | `card_writes` | `kort_skriver` |
| `carte_change` | `card_changes` | `kort_endrer` |
