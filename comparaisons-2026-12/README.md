# Voynich • Données de comparaison

[DenisSergeevitch](https://github.com/DenisSergeevitch), projet Voynich Decrypt, avec l’aide de Codex. Essais d’août à octobre 2026. Sélection publiée le 13 décembre 2026.

**Avec une clé cachée et une grammaire connue, le solveur retrouve plus de 96 % des groupes réservés dans chacune des 64 simulations Naibbe positives. Sur le manuscrit, le meilleur mélange des groupes coûte presque aussi peu de bits que l’ordre observé.** Un second essai aide à interpréter le [test de fabrication](https://github.com/alxbouchard/voynich-research/blob/5509e719d0383b5112650db3a9451c01a992d0f6/research/2026-12-19-fabrication/RAPPORT.md) du dépôt amont. Un texte parfaitement décodable peut aussi présenter un fort effet de copie.

| Question | Fichier | Unité |
|---|---|---|
| Le solveur récupère-t-il les messages artificiels ? | [naibbe.csv](naibbe.csv) | 48 essais de développement et 224 de validation |
| Quel concurrent décide du résultat sur le manuscrit ? | [couts.csv](couts.csv) | 10 coûts sur les mêmes 80 430 signes réservés |
| La copie exclut-elle un message ? | [masquage.csv](masquage.csv) | 82 lignes au total, une par famille, groupe source et partition |
| Quelles autres pistes ont été testées ? | [Autres essais et limites](autres-essais.md) | Mesures sur transcriptions et diagnostics synthétiques séparés |

Ces tableaux permettent de refaire les calculs résumés ici. Ils ne permettent pas de réentraîner les modèles. Ils ne contiennent ni transcription, ni image, ni texte candidat, ni clé. Les résultats proviennent d’un autre projet et sont présentés ici sans validation indépendante par le dépôt amont. Les échantillons de manuscrit ont pu servir à d’autres explorations.

## 1. Naibbe avec les rôles connus

**DECIPHERMENT-CHAIN-1, 10 septembre.** Le [chiffre de Michael Greshko](https://github.com/greshko/naibbe-cipher/tree/f2675ec5dd275268bc64dd48ea64fc0e0e9827a2) code une ou deux lettres par groupe. Le solveur connaît la structure des six tables, les trois rôles et les groupes de signes possibles. Il cherche les affectations aux lettres, soit 413 variables distinctes. Les tables de correspondance, le texte clair et les frontières effacées lui sont cachés. Dans [l’étude du 8 décembre](https://github.com/alxbouchard/voynich-research/blob/5509e719d0383b5112650db3a9451c01a992d0f6/research/2026-12-08-message-ou-generateur/RAPPORT.md), le découpage automatique construit son propre inventaire. Ici, le solveur cherche un découpage compatible avec un inventaire fourni. Comparer les pourcentages sans tenir compte de cette différence donnerait une fausse impression de réplication.

Chaque modèle de langue prédit un caractère à partir des quatre précédents au maximum, avec lissage de Witten-Bell. L’entraînement linguistique utilise ITTB et ISDT. Les messages proviennent de Celse, de la sélection latine Perseus et de Dante. Les tirages changent les clés et les extraits. Les 64 essais ne représentent pas 64 œuvres indépendantes.

La clé est ajustée sur les feuillets impairs, puis appliquée aux feuillets pairs. Pour chacune des deux langues, la recherche alterne découpage et clé sur trois tours, avec quatre départs et 100 000 propositions par tour. Le coût réservé le plus bas sélectionne la langue. Chacun des huit mélanges de groupes à l’intérieur des pages reçoit la même recherche complète et le même choix de langue. Le concurrent statique est une substitution homophonique dont le coût inclut les collisions.

### Lire les 272 essais

Dans `naibbe.csv`, le couple `phase` et `case_id` identifie une ligne. `p_drop` est la probabilité d’effacer une frontière. `plain_chars_total` compte les lettres normalisées avant chiffrement sur **tout** le texte. `cipher_tokens_total`, `fit_tokens` et `eval_tokens` comptent des groupes chiffrés, au total, à l’ajustement et à l’évaluation. La colonne `accuracy` donne la proportion de groupes réservés dont la chaîne claire entière est exacte. Une cellule vide indique une mesure inapplicable ou indisponible.

Pour obtenir le seuil, retenir les 32 lignes `develop` de type `order`. Leur marge maximale vaut 0,013350815. Le seuil fixé avant validation est le plus grand de 0,02 et de ce maximum augmenté de 0,01, soit **0,023350815 bit par signe source réservé**. C’est une règle de décision empirique. Pour chaque ligne `validate` de type `positive`, il faut une exactitude d’au moins 90 % et une marge strictement supérieure au seuil. Il faut au moins 14 réussites sur 16 dans chaque condition.

| Langue | Probabilité d’effacement | Groupes chiffrés d’ajustement | Exactitude minimale | Médiane | Marge minimale | Réussites |
|---|---:|---:|---:|---:|---:|---:|
| Latin | 0 % | 15 286–15 421 | 96,3454 % | 96,8884 % | 0,691829 | 16/16 |
| Latin | 3 % | 15 235–15 419 | 96,6735 % | 96,9039 % | 0,735147 | 16/16 |
| Italien | 0 % | 15 261–15 421 | 99,8575 % | 99,9230 % | 0,871449 | 16/16 |
| Italien | 3 % | 15 248–15 415 | 99,8402 % | 99,9022 % | 0,863665 | 16/16 |

Sur les 128 témoins de validation `order`, le mélange conserve les groupes et détruit leur ordre dans chaque page. Aucun ne dépasse le seuil (maximum 0,018957114). Les 16 essais `copy_challenge` ont une marge négative. Les 16 essais `fragment_challenge` manquent de contextes distincts et restent sans score. Ils sont exclus du décompte des 128 témoins.

### Refaire le calcul sur le manuscrit

La projection GC2a comporte 162 pages de paragraphes sur 80 feuillets physiques, hors f1r et cahiers D, E et O. Quarante feuillets servent à l’ajustement et quarante à l’évaluation. Les 16 848 groupes réservés incluent 1 595 groupes transmis littéralement et facturés. Les coûts incluent aussi la description de la clé et le choix de langue.

Dans `couts.csv`, prendre le plus petit coût parmi `static` et les huit lignes `shuffle`, puis retrancher `observed` et diviser par 80 430. Les chiffres ci-dessous sont arrondis.

```text
min(502728.724152, 300617.813180) − 299813.087816 = 804.725364 bits
804.725364 / 80430 = 0.010005289 bit par signe
```

Le huitième mélange limite la marge. Le résultat reste sous le seuil. Aucune lecture n’a été admise pour un transfert. La sélection du modèle italien ne constitue pas une identification de langue.

## 2. Un message réversible avec un fort effet de copie

**MASKING-SPECIFICITY-1, 18 octobre.** Exemple pédagogique avec un décalage de trois lettres. On chiffre `lune mer` en `oxqh phu`. Après chaque groupe, on ajoute une copie dont seule la première lettre avance d’un cran. On obtient `oxqh pxqh phu qhu`. Il suffit de vérifier puis de retirer les groupes pairs et d’inverser le décalage pour retrouver le texte normalisé. Les essais utilisent deux substitutions inversibles fixes. Les deux clés restent dans le groupe de leur source lors du partage des données.

On entraîne un réseau récurrent GRU par famille et par graine (8 × 3). Pour une même cible, on masque soit le groupe précédent le plus proche à une édition près parmi les 32 derniers, soit un autre groupe de même longueur, de fréquence et de distance voisines. Le score **A** est le surcoût du premier masquage par rapport au second, en bits par lettre cible. Les répétitions exactes ne servent pas de voisins à une édition.

Dans `masquage.csv`, chaque ligne correspond à un groupe dans une famille et une partition. Un même `group_id` peut revenir sous plusieurs transformations. Les colonnes `A_1701`, `A_1702` et `A_1703` sont des mesures répétées. La colonne `A` en donne la moyenne. Il faut au moins 20 cibles appariées dans chacun des documents attendus. Les groupes incomplets gardent leur ligne sans score.

Le seuil a été choisi sur les seules lignes admissibles de développement, avec neuf simulations de copie locale et cinq sources en prose, en vers ou à morphologie riche. Le milieu entre la plus haute valeur des textes ordinaires et la plus basse des copies donne **A ≥ 0,005643712**. Les textes chiffrés n’interviennent pas dans ce choix.

| Famille en évaluation | Groupes évaluables | A moyen | Au seuil ou au-dessus |
|---|---:|---:|---:|
| Message avec copie ajoutée | 9/9 | 0,627753 | 9/9 |
| Copie locale sans message | 9/9 | 0,016627 | 9/9 |
| Copies par paires sans message | 9/9 | 1,328582 | 9/9 |
| Prose | 4/4 | 0,001373 | 1/4 |
| Vers ou formules | 2/2 | 0,000033 | 0/2 |
| Morphologie riche | 2/3 | −0,006640 | 1/2 |
| Codage réversible allongé | 4/9 | 0,000544 | 0/4 |
| Pseudo-texte humain | 0/1 | — | — |

Les neuf messages avec copies sont décodables exactement après normalisation et franchissent chacun le seuil avec les trois graines. L’effet moyen diffère fortement de celui de la copie locale. Le simple dépassement du seuil ne suffit donc pas à conclure qu’il n’y a aucun message.

**Limite.** Pour la famille à morphologie riche, les trois modèles ont prédit moins bien que la référence fondée sur les seules fréquences de caractères. La validation globale a échoué. Ce test n’a pas été appliqué au Voynich.
