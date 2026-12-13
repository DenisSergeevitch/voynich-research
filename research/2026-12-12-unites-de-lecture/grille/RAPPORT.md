# Le scribe a-t-il recopié les colonnes d’une grille ?

**Sur les lignes examinées, l’ordre écrit prédit mieux le signe suivant que les 22 remises en ordre proposées.** Le lecteur sait retrouver les grilles cachées dans les textes de contrôle. Ce résultat met en difficulté cette façon précise de transposer une prose de structure comparable au latin ou à l’italien testés.

[Protocole fixé avant mesure](PLAN.md) · [Programme](routes.py) · [Décisions](manuscrit/summary.csv) · [Toutes les grilles](manuscrit/all.csv) · [Lignes retenues](manuscrit/loci.csv)

## Une prédiction sans deviner de lettre

Prenons `ABCDEFGH`. En remplissant trois colonnes, on écrit `ABC` puis `DEF` et enfin `GH`. En copiant une colonne à la fois on obtient `ADGBEHCF`. La longueur de chaque ligne détermine exactement comment annuler cette opération. Un copiste qui ferait toujours de même devrait laisser un indice. Réunir les anciens voisins devrait améliorer la prédiction sur de nouvelles lignes, même sans connaître la substitution.

Les grilles ont de 2 à 12 colonnes. On essaie l’opération et son inverse en traversant les espaces, sans changer de ligne. On choisit entre ces 22 ordres et l’ordre observé sur les seuls bifeuillets d’apprentissage. On exige un gain d’au moins **0,10 bit par transition** sur les autres bifeuillets et la même règle pour les deux éditions d’une même catégorie.

## Le lecteur retrouve-t-il une vraie grille ?

Nous avons pris douze passages latins de Celse et douze italiens d’Artusi. Chaque passage est redécoupé aux longueurs exactes des lignes d’un des quatre ensembles. On masque les lettres par une substitution simple ou à plusieurs signes possibles par lettre. Le lecteur reçoit seulement les signes de chaque ligne. Chaque passage sert à 22 grilles, soit **528 essais sur 24 passages**. Cela ne donne pas 528 textes indépendants.

- **528 sur 528** retrouvent exactement la largeur et le sens. Le plus petit gain sur l’autre lot atteint 0,313 bit en latin et 0,453 en italien.
- **Aucune alerte sur 73 témoins négatifs**. Il y a 24 passages sans grille, 24 avec leurs signes mélangés dans chaque ligne, 24 imitations par chaînes de Markov d’ordre deux et une production de Timm et Schinner.
- Les 22 règles sont admises dans les quatre ensembles. La récupération porte sur la permutation. Pour rendre les lettres, il faudrait encore connaître la clé.

[Passages et empreintes](etalonnage/messages.csv) · [Essais](etalonnage/recovery.csv) · [Décisions de transfert](etalonnage/gates.csv) · [Tests d’inversion et contrôle synthétique](etalonnage/checks.json)

Le [premier programme](https://github.com/alxbouchard/voynich-research/commit/88f53afeabeab040a7d162570d65598c4cff211e) pouvait réutiliser le début d’un passage entre ensembles. Le [correctif](https://github.com/alxbouchard/voynich-research/commit/a444ba9f0989b5c0a17ea5785f2794a6ddb507c1) fait avancer le curseur et vérifie la contiguïté des intervalles dans chaque livre. Nous avons refait puis [enregistré l’étalonnage](https://github.com/alxbouchard/voynich-research/commit/016883d6a7d990ced97b781a45598bbf562e0b2c) avant le transfert. Ces livres ont servi à d’autres recherches.

## Résultat sur le manuscrit

Chaque ligne P0 admise compte au moins 16 signes groupés. Les espaces sont ignorés. Les éditions ZL et IT décrivent le même livre. A et B désignent les catégories de Currier. Les lots sont séparés par bifeuillet et ont déjà servi à d’autres tests.

| Ensemble | Signes d’apprentissage | Signes d’évaluation | Ordre sélectionné | Meilleur gain d’une grille en évaluation |
|---|---:|---:|---|---:|
| ZL A | 4 564 | 6 523 | écrit | −0,790 |
| ZL B | 24 243 | 12 567 | écrit | −0,861 |
| IT A | 11 843 | 14 189 | écrit | −0,782 |
| IT B | 59 757 | 29 732 | écrit | −0,852 |

La dernière colonne donne, par faveur pour la proposition, la meilleure grille choisie **après** avoir vu l’évaluation. Même dans ce cas, la règle inverse de largeur deux perd partout. Le gain de l’ordre écrit contre lui-même est nul.

Ce test laisse ouverts les parcours sur des pages entières, les règles qui changent de ligne en ligne et les écritures où l’unité à déplacer diffère du signe groupé. Une absence de transposition de ce type est compatible avec une langue, un autre chiffre ou une production sans message.

## Reproduction and scope

Run from the [study directory](../REPRODUCTION.md) with its two source paths configured, assertions enabled and NumPy installed. Scores use within-line transitions, a unigram base with half-count smoothing, an unknown symbol and ten base-distributed pseudo-observations per preceding symbol. Fit all parameters on training rows only. Each held-out score is expressed in bits per transition relative to the training unigram model. The last column subtracts the unpermuted score and then maximizes over non-identity routes for description only.

```sh
tmp=$(mktemp -d)
python3 -B grille/routes.py --out "$tmp/a"
python3 -B grille/routes.py --controls "$tmp/a" --out "$tmp/b"
diff -rq grille/etalonnage "$tmp/a"
diff -rq grille/manuscrit "$tmp/b"
```

The archived calibration and transfer reproduced byte for byte in a second run. The program checks 2,760 round trips and compares 23 vectorized scores with direct calculations on test inputs. Strong performance on two books does not establish sensitivity to all source languages, noise processes or writing systems.
