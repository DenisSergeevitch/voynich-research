# Ce qui fait tomber les tables avec effacements

Lecture **après** le calcul 52 et après la consultation des transcriptions. Vérification des sources par le même lecteur. Il ne s’agit ni d’un arbitrage paléographique ni d’une réplication par une autre personne.

## Portée des contradictions

- À douze unités, pour 369 groupes de plusieurs unités présents sur plus d’un bifeuillet, 795 tables restent possibles. Elles produisent au plus 14 formes différentes et l’une de ces formes reçoit au minimum 1 430 positions sur 4 551. Les 521 autres types à plusieurs unités permettent d’éliminer toutes les tables. Il en faut au minimum trois **en plus des 369**. Dans l’ordre `eeo`, `lcheolshedy`, `ytcheeky`, il reste successivement 547, 48 et 0 tables. Les 16 ensembles minimaux de trois exigent tous `lcheolshedy`, dont la coupure est litigieuse.
- En imposant un appui plus ancien CD ou FG sur chacun des types **supplémentaires**, 391 sont possibles et le minimum passe à cinq, avec 188 ensembles ex æquo. Par exemple `chek`, `eeo`, `ololchey`, `qey` et `ytcheeky` laissent 757, 509, 53, 48 puis 0 tables. Avec CD et FG à la même position, les 97 types supplémentaires laissent 49 tables. Ce filtre ne vaut pas pour les 369 conditions de départ.
- Parmi les 795 tables, 16 ne butent que sur deux positions parmi les 5 093. Elles donnent chaque fois la chaîne **vide** sur `eeo` et `doee`. Toutes deux appartiennent au bifeuillet T3 et au début d’une ligne. Aucune graphie supplémentaire ne réparera ces tables. Pour les 108 tables qui n’annulent aucun des 890 groupes, l’échec porte au minimum sur huit types, avec au moins deux sorties nouvelles. Seize tables atteignent ce minimum en demandant `iiiiii` et `iiiiiii`. Accepter ces deux chaînes suffit pour admettre une lecture triviale qui remplace chaque occurrence d’une unité active par `i`. Exemple, conserver seulement `o k d y l sh`. Sur les 177 choix d’unités qui ne vident aucun groupe, on a forcément au moins un groupe de sept unités actives ou davantage.
- À huit unités, la base est de 122 groupes, avec 341 tables. Aux 122 il faut ajouter au moins six types pour imposer l’échec. Parmi les trois ensembles minimaux figurent ensemble `eeo eey dydydy keed ycheekeey ykeeochody`. Pour ces huit unités, 48 tables satisfont même les 251 types si l’on admet `iiiiii`. Les deux répertoires donnent les mêmes conclusions. Pour `dy` et `dydydy` en particulier, les six bases non vides qui peuvent figurer une fois et trois fois de suite comme entrée de nos deux répertoires sont `an che i re uu x`. Aucune identification de sens n’en découle.
- Résultats et témoins dans [summary.csv](../resultats/52-limites/summary.csv), [targets.csv](../resultats/52-limites/targets.csv), [examples.csv](../resultats/52-limites/examples.csv), [cores.csv](../resultats/52-limites/cores.csv), [diagnoses.csv](../resultats/52-limites/diagnoses.csv) et [bounds.json](../resultats/52-limites/bounds.json). Le minimum de six calculé sans condition de départ au stade 34 concerne un autre modèle, sans effacement.

## Dix-huit positions examinées à l’écran

Les nombres sont les rangs dans la ligne à partir de 1. Retrouver l’emprise, les lectures et le bifeuillet dans [positions.csv](../resultats/31-reperes/positions.csv). Les vues désignent les originaux Yale, Beinecke MS 408, décrits dans les inventaires du dossier. Les rectangles sont estimés. Le désaccord sur l’espace fait partie du problème d’identification.

| Ligne et rang | Vue | Lecture retenue par ZL et IT | Ce qui demande de la prudence |
|---|---:|---|---|
| [f114v.40](https://collections.library.yale.edu/iiif/2/1006273/full/full/0/default.jpg) 1 | 1006273 | `eeo` | Oblique sombre sur la zone des courbes, FG concorde. |
| [f105v.35](https://collections.library.yale.edu/iiif/2/1006259/full/full/0/default.jpg) 1 | 1006259 | `doee` | Deux petites courbes claires après les deux premiers signes, FG concorde. |
| [f104v.14](https://collections.library.yale.edu/iiif/2/1006257/full/full/0/default.jpg) 3 | 1006257 | `lcheolshedy` | Tracé compact. FG donne `ETCOE.SC8G`, soit deux groupes `lcheol.shedy`. GC ne les sépare pas ici. |
| f104v.29 4 | 1006257 | `cheokcheo` | FG donne `TCO.DTCO`, soit `cheo.kcheo`. |
| [f115v.2](https://collections.library.yale.edu/iiif/2/1006275/full/full/0/default.jpg) 1 | 1006275 | `ykeeochody` | Courbes rapprochées, FG `GDCCO.TO8G`, soit `ykeeo.chody`, GC joint. |
| f41r.4 2 | 1006154 | `ytcheeky` | Fin très pâle, les deux autres lectures CD et FG sont concordantes. |
| f40v.12 1 | 1006153 | `ycheekeey` | Deux zones de petites courbes autour du montant, CD et FG concordent. |
| f80r.53 2 | 1006218 | `eey` | Deux courbes avant le signe descendant, FG concorde. |
| f75v.12 7 et f84v.30 3 | 1006209 et 1006227 | `keed` | Les deux se trouvent sur M1, CD et FG concordent. GC présente deux terminaisons différentes. |
| f94r.6 9 | 1006240 | `chk` | Partie gauche peu contrastée, FG concorde. |
| f39v.8 8 | 1006151 | `chek` | Montant final en partie sous la ligne supérieure, CD et FG concordent. |
| f80v.37 4 | 1006219 | `ololchey` | Deux paires de même allure au début du dernier groupe, CD et FG concordent. |
| f75r.3 4 | 1006208 | `qey` | Descente à gauche près d’un trait voisin, CD et FG concordent. |
| [f43r.10](https://collections.library.yale.edu/iiif/2/1006158/full/full/0/default.jpg) 10 | 1006158 | `dydydy` | Trois paires répétées bien visibles, CD et FG concordent, GC donne `898989`. Un seul exemple dans ce registre. |
| f105r.25 2 | 1006258 | `cheodkedy` | Haut du montant proche de la ligne supérieure, FG concorde. |
| f77v.8 4 | 1006213 | `qodykey` | Deux montants de profils différents, FG concorde. |
| f105r.32 1 | 1006258 | `ycheochy` | Petit intervalle entre les deux parties, FG concorde. |

La réfutation sans condition sur les sons silencieux est ainsi particulièrement vulnérable aux groupes rares, aux espaces et à la liste des graphies autorisées. La concentration des lectures sur les groupes répétés reste une information distincte.
