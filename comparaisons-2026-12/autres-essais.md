# Autres essais et limites

[Retour aux tableaux de comparaison](README.md) · Voynich Decrypt, août à octobre 2026

Ces résultats sont tirés des comptes rendus de chaque expérience. Les trois CSV de cette branche couvrent uniquement l’inversion Naibbe et le masquage. Les identifiants ci-dessous distinguent les versions des autres essais. Plusieurs analyses réutilisent les mêmes feuillets. Il serait trompeur d’additionner leurs résultats comme des confirmations indépendantes.

## Sur les transcriptions

### La ressemblance entre groupes se concentre à très courte distance

**AUTOCOPIA-VERBUM-1, 12 août.** Dans le texte courant des feuillets impairs, conserver les lettres de a à z et les groupes de 2 à 12 caractères. Chercher le voisin le plus semblable parmi les 50 groupes précédents, sur la page en cours ou la précédente de l’échantillon. Pour chaque paire, diviser la distance de Levenshtein par la plus grande longueur. Le score du groupe est un moins la plus petite distance normalisée. Faire la moyenne sur les groupes qui ont au moins un voisin admissible, puis répéter après permutation de l’ordre dans chaque page.

| Transcription et positions examinées | Groupes du corpus | Score | Moyenne des permutations | Maximum | Nombre de permutations |
|---|---:|---:|---:|---:|---:|
| GC2a, 1 à 50 | 17 148 | 0,7558 | 0,7528 | 0,7551 | 999 |
| ZL3a, 1 à 50 | 16 578 | 0,7533 | 0,7501 | 0,7522 | 299 |
| GC2a, 3 à 50, vérification complémentaire | 17 148 | 0,7509 | 0,7489 | 0,7510 | 199 |

L’écart est faible. Sans les deux prédécesseurs immédiats, le score GC2a dépasse encore la moyenne des permutations mais reste dans leur plage. Les deux transcriptions décrivent le même manuscrit. La mesure ne permet pas de choisir entre une habitude graphique, une contrainte linguistique et un geste de copie.

**AUTOCOPIA-UNITAS-1, 12 août.** À l’échelle de la ligne, la comparaison porte sur les lignes antérieures de la page et celles de la page précédente de l’échantillon. Le score moyen vaut 0,2352, contre 0,2355 en moyenne après permutation des lignes dans la page. L’effet observé sur les groupes ne se transpose donc pas directement aux lignes.

### Une contrainte de parité

**TOKEN-CHECK-1, 31 août.** Peut-on répartir les signes en deux classes pour que le nombre de signes de la première classe soit presque toujours pair, ou presque toujours impair, dans un groupe complet ? Sur 27 pages et 14 feuillets physiques, chaque forme distincte de longueur au moins deux compte une fois.

Les 2²¹ affectations ont été parcourues, avec les deux parités possibles. Il faut trois signes au moins par classe. Chaque classe de finales et chaque parité avant la finale doivent représenter entre 20 et 80 % des formes. Parmi les 1 654 247 affectations admissibles, la meilleure couvre **1 134 formes sur 1 504 (75,4 %)**, sous les 90 % requis. Les simulations avaient donné 16/16 règles exactes retrouvées, 16/16 avec 2 % de violations et 0/80 témoins retenus. Aucune règle réelle n’a atteint l’étape de prédiction des finales cachées.

### Une substitution commune à deux passages

**SELF-CRIB-1, 31 août.** Deux chaînes reliées par une substitution bijective conservent le même motif d’égalité des positions. Parmi 16 190 fenêtres complètes de 64 caractères sur les 27 pages de développement, les 16 187 amorces admissibles distinctes de 32 caractères ont donné **16 187 motifs distincts**. Chaque amorce devait contenir au moins huit signes différents. Aucune paire distincte n’a donc fourni de clé à évaluer. Les témoins synthétiques avaient donné 32/32 relations retrouvées et 0/80 fausses sélections. Des parallèles plus courts ou approximatifs restent possibles.

### L’ordre de l’anneau de f57v

**CLAVIS-A-COMPLETION-1, 15 septembre.** Comparer l’ordre de l’anneau à 99 permutations, dans les deux sens, avec trois départs et 50 000 propositions par départ. Les huit simulations latines positives ont donné une récupération exacte de tous les groupes réservés et aucun des huit témoins n’a été retenu. Sur le manuscrit, la marge contre la meilleure permutation vaut **−1,449610 bit par symbole source**, pour une exigence supérieure à +0,02. La couverture de 53,4 % est descriptive. L’ordre ne passe pas le test. La branche C, distincte, est restée inachevée.

## Sur données artificielles ou textes connus uniquement

### Deux détecteurs sensibles au choix de la référence

**EDIT-MODE-POWER-1, 1ᵉʳ septembre.** Pour tester une mémoire des opérations d’édition, la référence redémarre à la dernière paire et conserve les mêmes paramètres. Même avec les paramètres générateurs fournis, le modèle à mémoire longue ne gagne plus de log₂(20) bits que dans **36/128** simulations positives, contre 0/128 témoins. Chaque cas comporte 3 639 prédictions. La part d’édition vaut 0,40 et la persistance 0,65. La sensibilité visée était de 80 %.

**RESET-CACHE-1 et RESET-CACHE-REPAIR-1, 1ᵉʳ septembre.** Le premier détecteur recherche un marqueur après lequel les mots récents prédisent mieux les répétitions que les mots antérieurs au marqueur. Il retrouve **69/128** marqueurs implantés, avec 0/128 sélections sur les témoins. Une révision sur 25 cas positifs déjà examinés passe de 8 réussites à 0.

**RESET-BACKGROUND-SWAP-1, 1ᵉʳ septembre.** Dans un autre diagnostic sur les 256 simulations initiales, le marqueur est désormais fourni. Seule la provenance des tables de fréquences de fond varie entre les deux conditions. Avec les tables estimées, **2/128** cas positifs passent le test. Avec les tables génératrices, **118/128** le passent. Les deux sous-groupes restent à 59/64 chacun pour une cible de 60/64. Aucune condition ne retient de témoin sur 128. Ces chiffres mesurent la qualification d’une règle connue sur les mêmes données, sans recherche de marqueur.

### Détecter la copie et récupérer le message sont deux objectifs différents

**COPY-PAYLOAD-REPAIR-9, 19 octobre.** Dans un essai ultérieur de récupération sur huit cas déjà examinés, cinq des six messages franchissent le critère de récupération. Deux seulement franchissent à la fois le critère de récupération et le critère de preuve. Pour le texte de Pellico, le rappel des caractères atteint 94,46 % sur l’ensemble et 93,24 % sur la première moitié, sous les 95 % exigés. Aucune nouvelle validation ni application au manuscrit n’a suivi dans cet essai.
