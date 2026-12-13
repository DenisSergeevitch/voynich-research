# Des premières substitutions aux essais de transfert

[Catalogue](README.md) · [Corrections](corrections.md) · [Scripts de 2025](archive-2025.md)

Plusieurs essais sont regroupés sous les deux identifiants « Decrypt Campaign ». Ces sous-essais détaillent les fiches du 15 et du 17 juillet 2026. Ils ne s’ajoutent pas au décompte des dossiers.

## 15 juillet • Six familles de clés

| Essai | Méthode | Résultat décisif |
|---|---|---|
| K1 | Substitution monoalphabétique globale vers le latin | Couverture de 16,813 % des occurrences. Le protocole n’avait pas été fixé avant l’observation. Candidat mis à l’écart. |
| K2 | Table latine à 20 positions tenant compte de la représentation R2 | Gain apparent de 1,105 bit par lettre. Échec sur les trois signaux simulés et les cinq critères finaux. |
| K3 | Table à 25 signes, avec rattachement des suffixes en italien | Les sept critères de lexique et de frontières échouent. Les jonctions choisies ne battent aucun des 16 placements appariés. |
| K4 | Renversement des paires et table de fréquences latines | Cinq simulations réussies. Le latin arrive deuxième sur le critère intermédiaire et les cinq critères finaux échouent. |
| K5 | Tables alternées réinitialisées à chaque unité de texte | Le mélange des groupes améliore le score. Cinq critères finaux manqués et défaut de reproduction à l’octet près. |
| K6 | Ordre M3 fixe et lettres triées pour chercher une correspondance hébraïque | Couverture lexicale proche de 35,1 % contre 57 % requis. La représentation réclame 5 407 positions pour un budget de 128. |

**M2.** Les cinq prédictions directionnelles du modèle de copie à partir d’un voisin antérieur ont échoué. L’asymétrie dans l’autre sens a été remarquée après coup. Elle peut guider une expérience ultérieure, sans valider le sens historique de copie.

**Naibbe avec exemples alignés.** Un essai de juillet retrouvait les 46 règles dans 20 cas avec des paires connues de texte clair et chiffré. Un sous-ensemble construit pour couvrir les règles suffisait déjà. Il faut le distinguer de [l’inversion de septembre](../comparaisons-2026-12/README.md), où les affectations aux lettres et le texte clair sont cachés.

## 17 juillet • Qu’est-ce qui a survécu au transfert ?

| Étape | Observation | Conséquence |
|---|---|---|
| P0–P1 | 154 contrôles logiciels réussis sur 154 dans l’espace de travail. Sélection préalable de la transcription IT2a pour le transfert. | Les contrôles portent sur l’intégrité des calculs. Le rejeu à partir des seuls fichiers du dépôt en réussissait 151 sur 154. |
| P2, ordre M3 | Sur 268 497 paires différentes à l’intérieur des groupes, 85,34 % d’ordres correctement prédits. Le modèle de voisinage local économise pourtant environ 145 964 bits de plus. | L’exactitude brute est insuffisante pour choisir une explication. |
| P3, grammaire des transitions | Les onze contrôles de calcul réussissent. La collection de références comparables est incomplète. | Pas de score sur le manuscrit dans cet essai. |
| P4, représentation R2 | Après correction du lecteur de fichier, 34 491 enregistrements et 256 permutations. Une association existe mais ne compense pas le coût des tables, alignements et exceptions. | La représentation est écartée sous ce décompte complet. |
| P5–P6 | 41 contrôles synthétiques du logiciel réussissent sur 41. L’examen documentaire n’apporte pas de nouvelle clé exécutable. | Les résultats de logiciel et de bibliographie ont des limites distinctes. |

## 27 juillet • Trois transcriptions

Le relevé de cette étape contient 40 701 groupes GC2a, 39 020 groupes ZL3a et 37 919 groupes IT2a-n. Leur somme de 117 640 observations décrit plusieurs représentations du même objet. Les filtres et les tailles changent selon l’essai. Certaines séries ajustent une règle sur les feuillets impairs de GC2a puis la transfèrent sans changement aux feuillets pairs et aux autres transcriptions.

Pour retrouver les essais suivants, chercher les numéros H26 à H51 dans le [tableau complet](catalogue.csv). Les effets positifs de H35, H36, H40 et H44 ont chacun une limite différente, résumée dans les [corrections](corrections.md).

## 5 août • Les essais conservés sous PRESERVATIO-1

Les essais ci-dessous ont été regroupés dans un seul dossier de conservation. Leur reprise a couvert quinze étapes. Les calculs de H47 et H50 ont un statut d’archive différent. Les résultats consignés de ces deux essais subsistent, mais leurs répertoires d’exécution temporaires avaient disparu avant la conservation.

| Identifiant à rechercher | Ce qui a été fait | Limite utile pour une reprise |
|---|---|---|
| PARILITAS | Présélection des jonctions et des rangs entre transcriptions, puis rejeu à l’identique. | Une relation entre rangs ne fournit pas de lecture. |
| BLOCKS-K5 | Mesurer la compression locale par blocs. Le score ajusté vaut 0,803 contre un maximum de 0,412 sur 999 permutations. | Les trois transferts réajustent la partition localement. |
| GENERANS | Transférer sans réajustement une grammaire à cinq états des jonctions entre groupes. Scores de 0,120747, 0,108520 et 0,103076. Les 2 997 témoins ont un score négatif. | La structure peut provenir en partie des conventions communes de transcription. |
| ORDINATIO | Retrouver la ligne entière avec cette compatibilité locale. L’ordre exact est retrouvé 38 fois sur 1 391, soit 2,73 % contre 6,32 % requis. | L’économie idéale de 0,487 bit par ligne reste également sous le seuil de 0,5. |
| INITIUM | Ajouter un état initial et la position aux jonctions. Le gain moyen atteint 0,525 bit par ligne. | La récupération de l’ordre exact reste insuffisante. |
| TRIFID-27, PONTIFEX, Hamming (7,4) | Présélections d’un fractionnement, du système Solitaire et d’un contrôle de faisabilité de code correcteur. | Les présélections ne constituent pas une recherche exhaustive de clés. |
| METRUM et relevés exploratoires | Examiner les différences de mesure, les bords, les sources et les légendes. | Observations destinées à proposer des hypothèses, sans critère de confirmation. |

## Deux autres ensembles de sous-essais

**ORDO-CHAPTER-1.** Dans les herbiers de référence, 94 % des feuillets de la deuxième série vérifiée ouvrent plusieurs chapitres. La reconstruction au niveau du chapitre conserve un score agrégé positif (z = 2,029 sur les cas vérifiés). Cinq critères hérités sur sept échouent, sans calibration propre à cette nouvelle unité. La [comparaison avec le classement alphabétique complet](corrections.md) change ensuite l’interprétation.

**MECHANICA V6.** Le générateur reproduit sept mesures de structure sur sept dans la phase de développement. Une nouvelle batterie reconnaît bien les douze cas V6, mais classe aussi comme V6 un témoin dont la syntaxe des initiales a été supprimée. Le taux de détection seul ne suffisait donc pas à attribuer un mécanisme au manuscrit. Voir la réplication du 15 août dans les [corrections](corrections.md).
