# Décisions arrêtées après le pilote et avant les nouveaux chiffrés

12 décembre 2026. La série pilote est archivée dans `resultats/03-pilote`. Quinze restitutions intégrales de la chaîne et cinq fois un seul `x` absent de l’apprentissage sur le même passage d’Artusi. La meilleure recherche a parfois été seule à converger sur les trois départs. Sept départs avec la même graine seront donc utilisés. Les corrections de longueur, les vocabulaires, les paramètres et le choix de la clé au coût minimal d’apprentissage restent ceux du pilote. Aucune sélection par le clair ou par les scores de transfert.

Les passages et les versions textuelles sont déjà localisés. Quatre couples distincts apprentissage/évaluation par langue et volume, dont deux dans un ouvrage du même auteur que le pilote et deux d’un autre auteur. Chacun fournit cinq chiffrés apparentés, lettres et homophones seuls (L), avec insertions (N), avec développements doubles (D), avec les deux (M), ou avec doubles, triples et un signe vide (T). À chaque cellule de vingt cas positifs correspondent quinze leurres. Quatre permutations alternantes, quatre brassages internes, quatre passages de l’autre langue, deux copies générées et une sortie de Timm. Les tailles réelles varient avec les encodages. Il s’agit de contrôles de fonctionnement dépendants, sans estimation binomiale du risque d’erreur. La source de Timm a été vérifiée pour sa convertibilité en unités avant ce verrouillage.

## Admission sans le corrigé

Le programme ne voit que des identifiants, l’ordre interne et les limites de lignes. La langue du modèle est imposée. Sur les lignes de transfert, exiger simultanément

- coût conditionnel C au plus 3,50 bits par lettre prédite avec quatre lettres de contexte
- avantage G sur le mélange des lettres d’au moins 4,00 bits et avantage U sur le mélange des codes entiers d’au moins 3,80 bits, cinq mélanges fixes dans chaque cas
- divergence KL des fréquences au plus 0,060 bit par lettre, au plus 1 % d’unités sans clé, au moins 1 000 prédictions connues et aucune ligne vide
- au plus 1 % des occurrences de transfert dont la valeur varie parmi les solutions à 0,005 bit par unité d’apprentissage de la meilleure ou plus proches. Tous les stades sont comparés, y compris le gagnant. Publier aussi la dispersion des sept solutions finales sans restriction de coût.

Une inconnue est rendue par `?` et pénalisée à la correction. L’absence d’un concurrent à faible coût ne certifie jamais l’unicité d’une clé. Les permutations constituent des références de destruction de l’ordre, sans être des tests de significativité.

## Trois conclusions possibles par langue et volume

1. **Chaîne**. Exiger l’admission des vingt chiffrés et le rejet des quinze leurres. Pour *chaque* positif, exiger au moins 95 % d’occurrences avec émission exacte et au moins 95 % de similarité par distance d’édition, ligne par ligne, rapportée à la somme des longueurs maximales. Toute cellule en échec reste fermée pour le manuscrit.
2. **Rôle**. Outre le niveau précédent, exiger sur chaque cas toutes les insertions correctement détectées et aucune fausse suppression, au moins 95 % de rappel et de précision des développements avec valeur exacte (y compris triples), ainsi qu’au moins 95 % des vraies émissions triples exactes. Si un rôle est absent, aucune fausse détection de ce rôle n’est admise. Publier les classes rares et les nombres de types erronés. Aucun silence sur une occurrence perdue.
3. **Mots**. En plus de la chaîne, exiger au moins 80 % des mots correctement rétablis à leur emplacement et au moins 0,90 de F1 des séparations internes dans chaque cas. Compter les lignes intégralement restituées avec et sans espaces.

Une cellule ouverte à la chaîne autorise seulement le calcul correspondant sur le manuscrit, avec la même porte d’admission. Les autres niveaux conditionnent ce qu’on peut en dire. Les lignes ZL et IT de `population.csv` et les regroupements du plan initial sont conservés. Fusionner les couples apprentissage/évaluation rigoureusement identiques, sans multiplier artificiellement les preuves. Ne proposer aucune valeur ou phrase tirée d’une clé rejetée. Même en cas de succès, il faudrait une validation indépendante sur des données de provenance extérieure avant de parler de lecture historique. Le protocole mesure des systèmes simulés proches des hypothèses du programme. Le dépassement des limites du modèle n’est pas un test de toutes les écritures possibles.
