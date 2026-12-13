# Règle de lecture pour le signe variable

13 décembre 2026, après l’énumération à valeur libre et avant la recherche de l’ensemble minimal de valeurs. Avec le répertoire élargi de 1 116 639 graphies, 58 parties fixes sont compatibles avec les 85 formes répétées sur au moins deux bifeuillets. Il en reste deux sur les 170 formes. Dans les deux cas, les six signes fixes donnent `i`, `e` est libre et le choix `e` muet convient partout. Les 58 parties fixes n’utilisent que des lettres du répertoire des chiffres romains normalisés. Ce sont des sorties anormalement peu diversifiées. L’emploi de ces lettres ne suffit pas à reconnaître un nombre.

## Un seul signe peut-il réellement prendre deux valeurs ?

Pour chaque table qui passe l’étape 78, prendre tous les mots du répertoire correspondant à chaque patron. S’il y a deux occurrences du signe libre dans un groupe, en conserver **toutes** les décompositions ordonnées, y compris les valeurs vides. Les 85 types et les 170 n’ont pas de cas à plus de deux occurrences du signe pour les tables concernées. Une valeur est une chaîne fixe de longueur quelconque. Chercher un plus petit ensemble de valeurs qui permette au moins un choix par forme. Le coût compte les valeurs distinctes, dont la chaîne vide si elle sert. Refuser de confondre l’obtention d’un ensemble couvrant avec une prédiction. Refaire le calcul en exigeant que même le signe variable laisse au moins une lettre.

Pour les ensembles minimaux de taille au plus deux, éprouver des choix déterministes lisibles, sans examiner des combinaisons arbitraires après coup. La même règle s’applique à toutes les occurrences de tous les types. Tester les contextes suivants séparément.

- Le premier ou le dernier signe du groupe. Un indicateur pour l’occurrence elle-même en première ou dernière position. La position paire ou impaire depuis la gauche, puis depuis la droite. La longueur paire ou impaire.
- Le signe immédiatement avant, puis immédiatement après, avec limites de groupe explicites. Égalité à un signe donné ou à la limite, séparément pour chacun. Présence de `q` initial. Ces critères ne dépendent pas du répertoire.
- Pour chaque règle couvrant les 85 formes, geler les valeurs et mesurer les prédictions sur le complément de 85 autres types. Toutes ces formes ont déjà été analysées. Ce test est interne. Les lectures de contenu devront toujours subir une validation distincte.

Une mesure de diversité doit rendre les collisions visibles. Sur les tables complètes déterministes, donner le nombre d’orthographes différentes et la forme la plus fréquente. Même plusieurs variantes numériques tolérées ne seraient pas une preuve d’un code numérique. Comparer l’optimisation du nombre de valeurs à une énumération brute sur de petits exemples et ne pas conclure à une impossibilité si une recherche est tronquée.
