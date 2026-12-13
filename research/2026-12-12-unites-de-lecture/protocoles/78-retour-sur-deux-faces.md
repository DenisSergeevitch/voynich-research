# Une impossibilité qui dépend de la bibliothèque

Compte rendu du 13 décembre 2026. Les résultats 60 à 66 précèdent la modification du répertoire, les résultats 74 à 79 la suivent. Les ensembles ont été choisis en examinant les données. Les termes *contradiction* et *impossible* ont ici un sens mathématique conditionnel. Ils ne s’appliquent ni à une langue entière ni à une autre transcription.

## Restreindre à une seule page

On demande si une seule table peut donner à chacun des signes `q o k ch e d y` une suite non vide de lettres, dont la concaténation forme une entrée du répertoire pour chacun des groupes. Plusieurs signes peuvent produire la même chaîne. La longueur n’a pas de limite ajoutée. Toutes les coupures compatibles avec le répertoire sont permises. Le sens de lecture direct ou inversé est le même partout. Le raccourci `C` dans les fichiers de calcul désigne `ch`. Les lexiques contiennent entre autres des flexions, des noms, des chiffres et des fragments. Les espaces sont ceux retenus par les transcriptions. On ne vérifie pas la syntaxe.

Pour garder des conditions plus homogènes, j’ai repris les 13 faces du groupe B où apparaît `qokchedy`. Les critères de passage d’une transcription à l’autre sont ceux du [protocole 65](65-une-page.md). Parmi les huit faces qui gardent l’ancre avec l’appui supplémentaire de CD ou FG, deux ne passent plus quand on exige les groupes répétés sur plusieurs bifeuillets. Le détail des groupes obligatoires est dans [regions.csv](../resultats/60-regions/regions.csv). Le champ `plus` de ce fichier concerne les **lectures**. Le même mot au stade 77 désigne un ajout de vocabulaire.

Sur [f106r](https://collections.library.yale.edu/iiif/2/1006260/full/full/0/default.jpg) et [f108r](https://collections.library.yale.edu/iiif/2/1006264/full/full/0/default.jpg), 58 positions répondent à cette sélection. Elles sont toutes attribuées à la main 3 dans la même section, avec appui de FG. Ce sont deux bifeuillets distincts, T4 et T6. Sur 13 types pour f106r et 15 pour f108r, il y en a 22 différents en tout. Avec 888 598 graphies, ou 890 348 après les quatre témoins médicaux, le plus petit nombre de types incompatibles est sept sur chacune des faces.

| Face | Une série de sept formes sans solution dans les deux premiers inventaires |
|---|---|
| f106r | `qokchedy cheo cheokey dchedy okcho qokedy ychedy` |
| f106r | La même avec `choky` à la place de `cheo` |
| f108r | `qokchedy cheody okchd okchey qody qokechy qokedy` |

Le test conditionné sur l’ancre est dans [61-conflits](../resultats/61-conflits/). Il restait à traiter les sous-ensembles sans ancre. Les [solutions du contrôle complémentaire](../resultats/62-sans-ancre/) montrent précisément pourquoi ce dernier compte. À f108r on trouve en sens inverse les sorties `suita uari stari suii satrii sutrii`. La sortie `sutarii` qui s’ajouterait manque dans les deux premiers inventaires. `suita` vient de la forme italienne [svita](https://github.com/unimorph/ita/blob/fa2cc6ce173643e748bd8f4162709365bdc98805/ita#L476569) et `satrii` de [Satriī](https://github.com/unimorph/lat/blob/050924c9f013e6aba4d7c87be243a1d79b6c5b10/lat#L40630). La normalisation mélange `u` et `v`. Une sortie admissible peut ainsi provenir d’une autre langue ou d’une entrée de paradigme isolée. Voir le [relevé des origines](../resultats/64-sources/morphology.csv).

## Supprimer un signe ou réunir les traits

J’ai essayé séparément d’effacer `ch`, d’effacer `e` ou de donner une valeur commune aux deux enchaînements `che` et `ech`. Dans le dernier modèle, `ch` et `e` hors combinaison gardent chacun une valeur fixe non vide. En cas de chevauchement, la lecture de gauche à droite prend le premier couple disponible, avant inversion. Les 22 types de réglage ne contiennent pas de chevauchement. [Règles et dénombrement](../src/joint.cpp) et [transfert](../src/joint.py).

Sur les deux premiers inventaires les nombres sont 15, 13 et 147. Aucune de ces 175 tables ne passe à la fois les 22 types et les neuf types supplémentaires présents sur les mêmes pages sans exiger la répétition et le troisième relevé. À lui seul, le groupe 10 de f108r.41, `keodky`, les met toutes en défaut. Ce groupe présente deux hautes hampes. ZL et IT concordent, FG appuie la lecture après conversion et GC porte `hco8h9`. Voir les [valeurs concurrentes](../resultats/63-deux-pages/predictions.csv).

**Correction après extension.** Avec les 226 291 graphies supplémentaires de la [bibliothèque latine](76-ferare.md), `xixiii` est présent. Trois des 175 anciennes règles lisent désormais `keodky`. Deux passent les 31 types, mais laissent échapper respectivement 22 et 28 des 170 types du même alphabet en B. Même les trois séries de sept sans solution en ont maintenant. Une table à signes non vides couvre les 22 formes en sens direct, par exemple `cccl.x.x.i.i.i.i`. Aucune de ce modèle ne couvre les 31.

| Variante | Passe les 22 types | Passe les 31 types | Passe les 85 types répétés en B | Passe les 170 types en B |
|---|---:|---:|---:|---:|
| `ch` muet | 483 | 3 | 2 | 0 |
| `e` muet | 417 | 2 | 50 | 2 |
| `che` et `ech` de même valeur | 3 441 | 9 | 2 | 0 |

Les deux passages sur 170 correspondent à **une seule table lue dans les deux sens**. Elle efface `e` et émet `i` pour chacun des six autres signes. Les 170 types deviennent cinq graphies. Les colonnes sont des tests distincts faits parmi les tables de la première colonne. Les 31 types ne sont pas tous répétés. Les [résultats complets](../resultats/77-deux-faces/counts.csv) et les [tables et leurs échecs](../resultats/77-deux-faces/tables.csv) permettent de contrôler ces chiffres.

## Ce qu’on peut vérifier même sans espaces

La [ligne f108r.7](66-blocs.md) présente une contrainte de répétition. Le premier groupe, incertain, a été écarté. Posons `A = q`, `B = ok`, `C = edy` et `D = ch` pour cette équation seulement. Les quatre groupes de rang 2 à 5 demandent exactement

```text
okedy   qokchedy   chedy   qokedy
B C   | A B D C  | D C   | A B C
```

La recherche porte sur un segment identique d’une source connue avec ces égalités internes, en autorisant la perte des blancs et les deux sens de lecture. Le [programme](../src/tandem.cpp) énumère les répétitions consécutives de `D C` et leurs extensions vérifiables. Le [contrôle](../src/blocks108.py) redécoupe les solutions et examine `okar chdy okar char`. Les essais artificiels sont dans [test_tandem.py](../tests/test_tandem.py).

- Dans les 21 475 979 lettres des références initiales, aucune correspondance des quatre groupes n’a de valeur non vide pour chaque signe. En autorisant les signes muets, le calendrier et les chiffres de textes modernes produisent des correspondances. Une longue correspondance de 3 698 lettres est liée à un passage de 1 849 lettres imprimé deux fois dans le fichier du [Liber mitis](https://alim.unisi.it/dl/resource/213). La sensibilité au doublon est consignée dans [66-double](../resultats/66-double/).
- Sur les 74 267 177 lettres supplémentaires, 405 découpages permettent 7 375 affectations à valeurs toutes non vides. Ils sont tous situés entre les indices 92 inclus et 317 exclu d’un seul fichier, la [table de Valère Maxime IX et le premier en-tête](https://github.com/cltk/lat_text_latin_library/blob/76229acaf02efd1964ac32009408a90b6f279758/valmax9.txt#L34-L181). Les chiffres disparaissent à la normalisation et les abréviations `ext.` et `init.` s’enchaînent. Aucun ne respecte les quatre limites de mots dans l’une ou l’autre segmentation. Aucun ne permet de continuer jusqu’au huitième groupe en maintenant tous les signes non vides. Un identifiant de découpage peut admettre à la fois des affectations avec et sans effacement. Il faut donc contrôler la colonne `written` des [extensions](../resultats/79-index/extensions.csv).
- Un recalcul sur le seul début retrouve les 405 cas. En partant de `Blandum` il n’en reste aucun. En ôtant aussi les étiquettes des 146 paragraphes et les lignes finales de navigation, aucun sur 55 542 lettres. Voir [les quatre versions](../resultats/79-index/summary.csv).

La recherche d’une copie exacte ne porte que sur ces sources. L’absence de copie n’affirme rien sur la possibilité d’écrire un texte original ni sur le sens des dessins. La longueur d’une coïncidence et le nombre de clés admissibles n’établissent pas une lecture.
