# Résultats qui changent avec le témoin choisi

[Catalogue](README.md) · [Fiches de toutes les recherches](catalogue.csv) · [Premières campagnes](campagnes.md)

Les fiches gardent les résultats de chaque étape. Pour retrouver la dernière interprétation, suivre les identifiants ci-dessous. Les corrections s’appliquent aux tests décrits.

## 1. Une amélioration du score latin peut résister à une comparaison et échouer à la suivante

| Suite d’essais | Ce que montrait la première mesure | Ce qui limite l’interprétation |
|---|---|---|
| H35 → H37, H39 | Distinguer l’initiale du reste du groupe augmente fortement le score. | Un mélange qui conserve les marges de première position explique l’essentiel du gain. |
| H36 et H44 | Les statistiques de Celse ou deux classes de signes nuls améliorent la comparaison à une référence linguistique. | L’ordre de sortie échoue. Aucun type inédit d’au moins sept lettres ne se transfère. |
| H40 → H51 | L’échange de voisins bat les 16 mélanges dans chacune des trois évaluations de H40. | H51 combine plusieurs opérations et perd face à l’ordre direct et au meilleur mélange. Le gain de H40 dépend de sa représentation. |
| H46 → H50 | Le fractionnement de Polybe produit un avantage d’ordre après convergence. | Il reste derrière le meilleur témoin apparié. Aucun type long réservé n’est retrouvé. |

**ROTA et BLOCKS.** Une dépendance entre début et intérieur de ligne peut être réelle sans financer une clé complexe. Dans ROTA, le gain de 49,905 bits sur les feuillets pairs de GC2a couvre environ 2,2 % des 2 297,931 bits de la clé. Dans BLOCKS, la partition est réajustée dans chaque échantillon. On peut reproduire la compressibilité locale sans avoir découvert une partition commune.

## 2. Le classement alphabétique peut imiter un ordre transmis

**NOMINA-HERBARUM.** Parmi 2 372 propositions retenues pour l’examen des sources, 1 112 reprennent une proposition issue d’une autre lignée. Compter les fichiers comme des avis indépendants gonfle la corroboration. Comparer les sources après déduplication des filiations.

**HERBA-VISION-2.** Le premier lot contient 142 paires vérifiées pour un minimum fixé à 148. L’ancienne conclusion négative a été retirée. À 183 paires, le score agrégé remonte à z = 3,452 mais deux des sept conditions de robustesse échouent. Ce résultat porte sur des manuscrits de comparaison.

**ORDO-CHAPTER.** Les premiers témoins conservaient seulement la première lettre. Le classement par la graphie entière du nom explique le signal résiduel attribué à une transmission de l’ordre. L’inférence initiale de transmission a été retirée. Distinguer aussi le chapitre du feuillet, qui peut porter plusieurs débuts de chapitre.

**LEXICOGRAPHIA.** Un bloc d’apprentissage contigu ne détermine pas les 276 relations entre classes. Forcer toutes les orientations rend le score dépendant de choix arbitraires. La reprise autorise l’abstention et mesure la couverture. Trois séries sans ordre donnent chacune 0/500 faux positifs, mais le mélange de blocs en donne 2/8 avant l’arrêt. Un ordre local peut survivre au mélange. Dans le test distinct sur le Voynich, la précision atteint 59,68 % à 96,92 % de couverture, loin des 90 % requis. Le transfert par cahier n’a pas été déclenché.

## 3. Trouver un bon optimum ne garantit pas de retrouver la clé

**PANDECODER.** Un premier filtre limité aux minuscules a presque vidé le texte latin de Celse en capitales. Les cellules correspondantes de la première version ont été invalidées. Les résultats après correction varient encore selon l’œuvre. Séparer des passages d’un même livre mesure autre chose que transférer à un auteur différent.

**Sélection réelle.** Les 54 candidats de la première recherche ont tous échoué à l’examen de stabilité. Dans 23 configurations, les mêmes solutions réapparaissaient, mais les témoins reproduisaient une stabilité au moins équivalente. Les 1 728 exécutions ne constituent pas autant d’hypothèses indépendantes.

**Homophones.** Le premier rejet pour cause de bigrammes de mots a été retiré, car ce témoin n’était pas éliminatoire. Des fragments répétés ont ensuite mis en évidence une mémorisation. Avec le coût complet, le modèle reste stable dans 9/9 essais initialisés avec la vraie clé, mais la recherche à l’aveugle réussit seulement 1/36 fois à cette étape. La version suivante atteint le seuil de récupération dans 10/12 simulations, sans qu’aucune configuration satisfasse toutes les conditions. La puissance, la stabilité et le coût doivent être publiés séparément.

## 4. Une structure détectée ne choisit pas à elle seule une origine

**MECHANICA-FAMILIA.** Le bilan du 14 août s’arrêtait à la calibration. La réplication du 15 août l’a dépassée. Le classificateur sur séquences brutes admet la famille mécanique et les deux demi-échantillons vont dans ce sens. Sur le corpus entier, la mesure par caractéristiques interprétables place le manuscrit hors des trois familles étudiées. La règle demandait l’accord des deux mesures. La comparaison reste indécise.

**ZODIAC.** Le test d’identité individuelle manque de sensibilité, avec au mieux 4 réussites sur 16 dans une cellule. Le test d’ensemble échoue dans les 24 simulations positives. Aucun des deux ne tranche l’identité dans le manuscrit. La position ordinale, elle, a été évaluée après calibration et donne 8,75 % de réponses justes sur GC2a. Il s’agit de trois questions distinctes.

**COPY-PAYLOAD.** Les versions successives réutilisent des échecs connus. La version 4B atteint 95,06 % de rappel global sur Pellico mais échoue sur la première moitié. La version 9 atteint 94,46 % globalement et 93,24 % sur cette moitié. Le témoin [à copie réversible](../comparaisons-2026-12/README.md) établit la compatibilité entre copie et message. Il ne valide pas un décodeur du manuscrit.

## 5. Certaines pistes attendent surtout de meilleures mesures

- **ALLOGRAPHIA.** Reconnaître deux grandes catégories de signes ne garantit pas la précision nécessaire pour leurs variantes fines. Le macro-F1 des grades atteint 0,3393 contre 0,80 requis.
- **BODY-SPECTRA.** Sur f47r, le 90ᵉ percentile de l’erreur de recalage vaut 3,691 pixels pour un maximum de 3. Le test infrarouge n’a pas suivi. L’historique des corrections et la correspondance des éclairages restent à établir.
- **SPATIAL-ADDRESS.** Les critères d’appariement laissent au plus quatre cas de développement et aucun cas d’évaluation. Cet essai ne mesure donc pas l’absence de copie spatiale.
- **CLAVIS.** La pause du 3 septembre puis l’arrêt faute de ressources du 10 septembre ont été suivis d’une exécution de la branche A le 15 septembre. Elle échoue face aux permutations de l’anneau de f57v. La branche C reste inachevée.
