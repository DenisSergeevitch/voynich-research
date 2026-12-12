# Régler une lecture aux longueurs mélangées

12 décembre 2026. Les vingt paires sont fixées dans `02-materiel`. Aucun recouvrement de 80 caractères, un de 60 dans le pilote, des passages communs de 40 lettres, y compris des citations de Dante. Aucun message n’a été chiffré pour l’essai. Les modèles d’état antérieurs ont échoué, certains signes ne sont pas représentés sur le volet d’ajustement de A. La population ZL de transfert est la même entre A et A1 et n’est jamais comptée deux fois comme preuve indépendante.

## Les quatre rôles et les témoins

Tirage secret d’une table à 29 identifiants dans la version courte et 31 dans la longue. L’algorithme ne connaîtra ni le nombre de signes totalement absents, ni le nombre d’homophones. Une entrée par lettre normalisée, puis zéro, une ou deux entrées vides, des groupes entiers et des homophones parmi les lettres fréquentes jusqu’au nombre de positions prévu. Le vocabulaire complet de développement contient 12 CV, 12 VC, 8 CVC et 4 CCV fréquents par langue. Les groupes de forme `qu` sont admis par la convention orthographique u/v. La position dans un mot pouvant être lue comme deux ou trois lettres est contractée avec probabilité 0,86 si c’est possible. Plus longue valeur d’abord. Les signes vides sont introduits entre les valeurs, sans recours à la segmentation dans le texte chiffré.

| Cas | Valeurs multiples | Valeurs vides |
|---|---|---|
| L | aucune | aucune |
| N | aucune | deux |
| D | deux CV et deux VC | aucune |
| M | deux CV et deux VC | deux |
| T | un CV, un VC, un CVC et un CCV | une |

Les deux premières valeurs de chaque catégorie seront tirées dans les listes d’après les graines fixées, sans imposer leur apparition dans le transfert. Noter séparément les valeurs invisibles et les erreurs sur valeurs rares. Ajouter une alternance de deux clés indépendantes par position dans une ligne, une permutation des lettres par ligne, une erreur de langue de référence sur M, et des copies artificielles dont le générateur du dépôt. Ajuster les lignes des témoins sur des longueurs tirées parmi celles observées dans l’apprentissage ZL. Des limites de lignes correctes du clair sont fournies, ce qui peut faciliter la récupération. Les divisions internes du clair restent cachées. Aucun test ne suppose qu’un groupe EVA est un mot.

## Recherche et décisions

Deux estimations à distinguer. La première cherche la valeur de chaque symbole, y compris sa longueur. La seconde apprécie la lisibilité du transfert sans avoir accès à sa réponse. Le pilote peut servir à régler la fonction d’ajustement et la prudence sur les signes rares. Chaque choix sera arrêté avant la première recherche sur les 16 paires finales. On gardera les scores du pilote et les échecs. Le solveur n’a jamais accès aux lettres à récupérer, aux vrais groupements ni aux identifiants du manuscrit. Il optimise seulement sur les chaînes d’apprentissage.

Exiger de toute lecture éventuelle du livre une probabilité transférable à des lignes longues, le respect de seuils de coût et de contraste décidés avant la mesure, et un contrôle contre un mécanisme ne produisant aucun message. Toute valeur donnée à une entrée jamais vue à l’apprentissage sera inscrite inconnue. Les scores de mots et de caractères sur témoins ne changent jamais une clé. Même une réussite sur les nouvelles données artificielles ne rendrait pas les pages de transfert du livre historiquement aveugles.
