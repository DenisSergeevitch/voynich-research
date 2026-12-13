# Vérifications après publication des premiers rapports

**13 décembre 2026.** Une seconde lecture par agents IA a révélé deux erreurs et plusieurs limites à préciser. Cette revue interne ne remplace pas une évaluation scientifique extérieure.

## Calculs des graphies

Dans le [certificat](../src/certificate.py), le champ `first_five` compte les tables compatibles avant la dernière vérification, qui est celle de `qokchedy`. Dans l’ordre affiché des six formes, les cinq évaluées en premier sont les **cinq dernières**. Le premier rapport avait inversé ce libellé. Les comptes 1 306 dans un sens et 68 dans l’autre, puis zéro sur six avec le répertoire d’origine, sont inchangés.

Le contrôle des 826 formes vérifie l’extension de sept unités à 26 à partir des **mêmes** 8 036 tables sur sept signes. Les deux programmes ne constituent pas une répétition indépendante des premières étapes. Les 627 blocs des témoins correspondent à 601 suites distinctes après application du masque. Le rapport précise maintenant aussi le résultat obtenu si les témoins sont filtrés par leurs propres répétitions.

## Tests artificiels des légendes

Dans [length_controls.py](length_controls.py), `reshuffle` et `flat_panel` modifiaient les longueurs des groupes artificiels, puis les permutations conditionnelles et les paires de longueur égale réutilisaient les longueurs initiales. Les colonnes conditionnelles de ces deux diagnostics étaient donc incorrectes. Les simulations d’injection de vrais marqueurs et celles d’un effet limité au panneau n’utilisaient pas ces deux transformations.

La correction construit les permutations et les paires à partir du gabarit simulé. Le flux des permutations des autres expériences est conservé. Un flux indépendant de graine de base 621215 est réservé aux deux diagnostics. Quand les longueurs sont redistribuées, le nombre d’affectations possibles change d’un échantillon à l’autre. Le fichier donne le minimum et le maximum. Quand elles sont constantes, les scores sur toutes les paires et sur celles de même longueur doivent coïncider dans chaque tirage.

| Comparaison et contrôle | Alertes conditionnelles avant | Après | Tirages |
|---|---:|---:|---:|
| Figures et dispositifs, longueurs redistribuées | 7 | 4 | 200 |
| Figures et dispositifs, taille 6 et effet de panneau | 2 | 1 | 200 |
| Fragments et récipients, longueurs redistribuées | 1 | 0 | 200 |
| Fragments et récipients, taille 6 et effet de panneau | 7 | 6 | 200 |

[Ancienne version](https://github.com/alxbouchard/voynich-research/blob/4518c6aab10d5532c12841e57175360090e7815b/research/2026-12-12-unites-de-lecture/images/longueur/length.csv) · [Recalcul](longueur/length.csv) · [Scores du manuscrit](mesures/results.csv)

Le programme de mesure a été relancé dans un dossier vierge avec la nouvelle calibration. Les six fichiers de `mesures` sont identiques octet par octet. Les affectations à longueur fixe du manuscrit n’avaient jamais subi les transformations simulées. Dans les bains, le score parfait de M2 repose sur f83v.34 face à seulement trois légendes de dispositif. M3 fournit 53 des 63 paires. D’où l’importance de donner à la fois le nombre de paires, les effectifs par bifeuillet et le score pondéré.
