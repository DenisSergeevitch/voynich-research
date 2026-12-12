# Test de récupération, choix des passages

Le 12 décembre 2026. J’ai contrôlé le volume de chaque main dans la partition existante, les longueurs disponibles chez les quatre auteurs, quelques lignes de balisage et les fréquences CV, VC, CVC et CCV des 47 références. Les chaînes témoins de cette étude n’ont pas encore été générées et aucune nouvelle optimisation de clé n’a eu lieu.

## Textes

- Modèles latin et italien inchangés, 34 et 13 fichiers respectivement, avec les empreintes de la [campagne précédente](../../2026-12-12-initiales-masquees/resultats/19-cles/snapshot.json). Alphabet normalisé de 22 lettres et divisions éditoriales séparées pour la notation. Une lettre normalisée ne préjuge d’aucun son.
- Pilote de mise au point sur de nouveaux extraits de [Celse](https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/669d3657637ee44fb0aed2c37dd0f95c2b062193/data/phi0836/phi002/phi0836.phi002.perseus-lat5.xml) et d’[Artusi](https://www.gutenberg.org/ebooks/59047). Les passages de contrôle final des mêmes auteurs restent distincts du pilote et des essais 17 et 33. Les livres entiers ont déjà servi à des inventaires du dépôt.
- Contrôle supplémentaire avec les [paragraphes d’Abélard](https://www.thelatinlibrary.com/abelard/historia.html) hors titres en capitales et navigation, et le [commentaire de Boccace](https://www.gutenberg.org/ebooks/47565) du fichier Gutenberg 47565, lignes 107 à 9725 incluses sans lignes de titre en capitales, numéros de section isolés ni lignes de notes de leçon. La ponctuation est traitée comme dans la précédente étude. Les citations italiennes et passages en latin de Boccace peuvent perturber le test. Le texte cite Dante présent dans le modèle. On vérifiera la longueur des recouvrements avant de retenir un extrait.
- Modèle latin ou italien fourni au solveur. Aucune détection ouverte de la langue.

## Partition

Les numéros sont des décalages de lettres normalisées à partir de zéro, avancés au début du mot suivant si nécessaire. Compléter le dernier mot de chaque extrait. Classer les cas selon la **taille du signal d’apprentissage**, les noms court et long décrivant cette épreuve. Prendre les lignes manuscrites des deux groupes A, B, puis dans A seulement la main 1 et dans B la main 2 puis 3, comme croisements distincts. Ces cinq mesures se recouvrent. Le contrôle court emploie une cible de 3 600 lettres d’apprentissage pour garantir une marge sur les 3 928 signes disponibles dans A main 1, le contrôle long 8 000 avec une marge sur les 9 996 de B main 2. Fixer une longueur **en signes** pour les applications réelles et indiquer les longueurs obtenues sur les cas chiffrés. Sur le manuscrit prendre les premières lignes entières atteignant cette taille sur les bifeuillets d’apprentissage. Le score est calculé sur toutes les lignes admissibles d’évaluation. Pour l’étude de sensibilité IT, appliquer exactement les mêmes tailles et le même critère. Les partitions du livre ne changent jamais. Aucun passage n’est sélectionné selon le score.

| Série | Auteurs par langue | Départ court | Départ long | Distance vers le transfert |
|---|---|---:|---:|---:|
| Pilote | Celse ou Artusi | 8 000 | 38 000 | 5 200 court, 9 600 long |
| Final 1 | Celse ou Artusi | 72 000 | 132 000 | 5 200 court, 9 600 long |
| Final 2 | Celse ou Artusi | 184 000 | 213 000 | 5 200 court, 9 600 long |
| Final 3 | Abélard ou Boccace | 2 000 | 17 000 | 5 200 court, 9 600 long |
| Final 4 | Abélard ou Boccace | 36 000 | 50 000 | 5 200 court, 9 600 long |

Chaque transfert contient au moins 3 000 lettres. Contrôler l’absence d’un extrait commun de 80 lettres consécutives avec le modèle, les anciens extraits de Celse et Artusi des étapes 17 et 33, ou une autre partie nouvelle. Pour tout échec, essayer les deux décalages de la paire augmentés de 1 000 en 1 000 jusqu’à six fois si possible. Si les échecs persistent, conserver le cas à part et déclarer le sous-ensemble incomplet. Aucun remplacement par un texte favorable. Rapporter aussi des recouvrements plus courts par paliers 40 et 60 sans les utiliser pour choisir les cas. Les données historiques, l’inventaire des passages et les clés des messages artificiels n’entrent jamais dans le programme d’optimisation.

## Encodages

Même alphabet d’environ 28 à 31 types de signes, y compris des homophones de lettres fréquentes. Rôles à reconnaître sans fournir leurs identifiants, unités simples, signes vides, groupes de deux lettres (CV ou VC), et un groupe de trois lettres dans certains essais. Une même séquence claire est utilisée pour les variantes d’un cas. Les unités multiples sont produites à l’intérieur des mots, avec un usage facultatif. Une valeur développée peut également être écrite avec des lettres. Les blancs des mots sont cachés. L’alignement signe par signe est connu seulement du générateur et de la notation. Les signes rares sont évalués même quand la preuve pour leur valeur est faible. Détailler les traitements avant l’optimisation du pilote.
