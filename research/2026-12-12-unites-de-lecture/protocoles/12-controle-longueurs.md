# Validation du vérificateur de clés

La campagne de rang trouve une indépendance de toutes les colonnes observées dans les 60 sélections. Les textes de comparaison et les anciens passages sont connus. Les contrôles ci-dessous n’ont pas encore été générés. Les clés à évaluer sont nouvelles et la méthode ne se sert d’aucun score de langue.

## Matériel

Extraire des passages de 4 300, 1 400 et 1 600 lettres au minimum avec les règles de `material.py`, aux débuts suivants, augmentés de 4 600 puis de 6 300 pour les deux derniers passages. Celse et Artusi, 360 000. Abélard, 61 100. Boccace, 300 000. Vérifier la non-réutilisation des 80 lettres consécutives des extraits de la campagne initiale et des essais 17 et 33. Un éventuel recoupement avec les références d’apprentissage sera déclaré. Les livres ont déjà servi aux équations et ne sont pas des données historiquement vierges. Générer les cinq chiffrés L, N, D, M et T avec 29 entrées et les mêmes tirages paramétrés qu’en validation, avec des graines dérivées par `uid` des listes commençant par `lengths-1`, puis auteur et nature du tirage. Quatre triplets de passages et vingt chiffrés apparentés.

## Comparaisons

Calculer le rang pour les 4 300 lettres à partir des seuls symboles. Prendre des lignes courtes indépendantes dans l’ordre de longueur, puis de rang initial. Donner au lecteur seulement les nombres de lettres normalisées pour ces lignes. Exiger les bonnes tailles pour tous les signes vus et toutes les lignes de contrôle. Mesurer les erreurs de longueur sur le transfert sans imputation. Examiner explicitement toute occurrence d’un signe absent de la base.

Ensuite dévoiler au programme un petit nombre des lignes claires correctement alignées pour en tirer les lettres elles-mêmes. Choisir uniquement sur les symboles parmi les lignes de base, à chaque étape celle qui ajoute le plus de types encore inconnus, puis la plus courte et la plus précoce. Ne pas prétendre à un minimum. Comparer le contrôle des seules tailles et le contrôle des chaînes. Exiger des tailles dans le domaine 0 à 3, une table unique sur les signes observés, des lignes de vérification séparées satisfaites, puis la restitution intégrale du transfert avec la même clé. Toute ambiguïté, erreur ou inconnue vaut abstention pour une lecture complète. Les indices ne sont des mots entiers ni des syllabes imposées.

Comme témoins altérés, ajouter une lettre à la première longueur de base. Ajouter une lettre à la première ligne de contrôle. Changer la première lettre de cette même ligne en une autre sans changer sa longueur. Corrompre une seule lettre des lignes alignées servant à reconstruire la clé. Contrôler aussi le cas d’une ligne altérée seulement à l’évaluation finale et celui d’un symbole manquant. Mesurer séparément les refus et les ambiguïtés qui survivent. Le test n’a aucun moyen de détecter une lecture cohérente mais fausse si les textes de vérification sont eux-mêmes fabriqués à partir de cette lecture.
