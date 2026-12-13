# Voynich Decrypt • Catalogue des recherches

[DenisSergeevitch](https://github.com/DenisSergeevitch) · Avec l’aide de Codex · Édition du 13 décembre 2026

**[Chercher dans les 541 fiches](catalogue.csv)** · [Corrections à connaître](corrections.md) · [Premières campagnes](campagnes.md) · [Tableaux numériques](../comparaisons-2026-12/README.md)

Aucune clé, langue ou lecture continue du manuscrit n’a été validée. Ce répertoire sert à retrouver une tentative avant de la refaire. Dans le CSV, chercher un nom, une méthode ou un terme comme `homophone`, `bigramme`, `zodiaque`, `Naibbe`, `f57v` ou `copie`. Le résultat et sa limite figurent sur la même ligne.

## Par où commencer ?

| Question | Où regarder | Ce qui ferait une différence |
|---|---|---|
| Une clé latine ou italienne donne quelques mots convaincants. | [K1 à K6 et les transferts de juillet](campagnes.md), puis [H36, H40, H44 et H51](corrections.md) | Conserver la clé sur des feuillets réservés, mesurer les mots longs nouveaux et facturer les exceptions. |
| Le chiffre ressemble à Naibbe. | [Les 272 cas et les coûts du manuscrit](../comparaisons-2026-12/README.md) | À textes et longueurs constants, faire varier ce que le solveur connaît des rôles et du découpage. Réajuster aussi les clés sur les mélanges. |
| Les mots voisins se ressemblent. | [AUTOCOPIA et COPY-PAYLOAD](copie.md) · [Témoin réversible](../comparaisons-2026-12/README.md) | Retirer les deux voisins immédiats, puis vérifier si un texte avec un message récupérable déclenche le même signal. |
| L’ordre des plantes suggère un lexique. | [Corrections ORDO et LEXICOGRAPHIA](corrections.md) | Contrôler le classement par le mot entier. Séparer classement global et blocs localement ordonnés. |
| Les légendes semblent correspondre aux dessins. | [Tests des noms et des référents](legendes.md) | Dédupliquer les identifications publiées et apparier les témoins sur la longueur et la position. Distinguer identité, classe et rang. |
| Un détail graphique pourrait départager deux lectures. | [Images et tracés](images.md) · [Accès aux sources](sources.md) | Vérifier le recalage, les conditions d’éclairage et la précision de la tâche fine avant de comparer des lectures. |
| Un générateur reproduit plusieurs régularités. | [Réplications et contrôles](validation.md) · [Désaccord entre les deux mesures](corrections.md) | Comparer aussi les statistiques du corpus entier, sur des familles tenues à l’écart de l’ajustement. |

## Les recherches par thème

| Chapitre | Fiches | Quelques mots à chercher |
| --- | --- | --- |
| [Chiffres, clés et décodeurs](chiffres.md) | 156 | Substitution, permutations, transpositions, homophones, nomenclateurs, Naibbe, Farnèse |
| [Ordre, positions et structure des pages](ordre.md) | 68 | Séquences, colonnes, cahiers, lignes, débuts et fins, classement des herbiers |
| [Signes, groupes et segmentation](groupes.md) | 84 | Graphies, alphabet, frontières, morphologie, contraintes sur les groupes |
| [Copie, mémoire et génération](copie.md) | 49 | Voisins, répétitions, édition, masquage, mémoire lexicale et récupération du message |
| [Images, tracés et mesures physiques](images.md) | 37 | Allographes, lecture des tracés, superposition, numérisation, multispectral |
| [Légendes, illustrations et référents](legendes.md) | 27 | Plantes, bains, pharmacie, zodiaque, correspondances texte-image |
| [Langues, lexiques et textes comparés](langues.md) | 24 | Latin, italien, autres langues, identification lexicale et modèles de langue |
| [Étalonnage, réplications et audits](validation.md) | 57 | Sensibilité, témoins, simulations, contrôles de calcul et revues critiques |
| [Sources, corpus et provenance](sources.md) | 12 | Transcriptions, accès, inventaires, préparation des données et sources externes |
| [Explorations de mars 2025](archive-2025.md) | 27 | Les 27 scripts numérotés de la première exploration |

Chaque fiche possède un thème principal pour ne figurer qu’une fois dans le tableau. Une piste transversale peut se trouver dans plusieurs chapitres sous des identifiants différents. Le CSV est classé par date de dossier, puis par nom. Les chapitres sont classés par identifiant.

## Comment lire les états

| État principal | Nombre | Interprétation |
| --- | --- | --- |
| Observation | 92 | Effet mesuré dans le cadre indiqué. Une explication historique reste à démontrer. |
| Test négatif | 227 | La comparaison a été faite et la proposition n’a pas satisfait le critère indiqué. |
| Étalonnage | 42 | Résultat sur témoins ou cas connus. La fiche précise si le seuil a été atteint. |
| Données ou puissance insuffisantes | 65 | Les données, la couverture ou la sensibilité limitent la conclusion. |
| Invalide ou retiré | 23 | Une erreur ou une correction empêche de retenir la conclusion initiale. |
| Partiel ou indécis | 34 | Une étape manque, le résultat est limité à un sous-ensemble ou plusieurs mesures ne concordent pas. |
| Projet | 17 | Protocole ou hypothèse. L’exécution éventuelle figure dans un autre dossier. |
| Revue ou contrôle technique | 11 | Travail documentaire, préparation, audit, reproduction ou vérification du logiciel. |
| Résultat non établi | 3 | Les éléments consultés ne permettent pas de conclure. Ne pas traiter la piste comme épuisée. |
| Archive exploratoire | 27 | Script de 2025 sans conclusion validée. |

L’état résume la limite principale. Le texte de la fiche précise ce qui a réellement été mesuré. Par exemple, une perte sur le manuscrit, un détecteur qui manque les messages simulés et une expérience privée de données utilisables appellent trois suites différentes.

## Périmètre et provenance

Le recensement couvre les **513 dossiers Voynich datés** de juillet à octobre 2026 (138 en juillet, 342 en août, 15 en septembre et 18 en octobre), **une vérification documentaire Yale** et **27 scripts exploratoires de mars 2025**. Les dossiers portent leur date d’origine, parfois antérieure au dernier calcul. L’identifiant et la date distinguent les reprises portant le même nom. Les fiches incluent les projets, vérifications, versions abandonnées et reprises. Un même dossier peut contenir plusieurs sous-essais. **541 fiches ne signifient donc pas 541 expériences indépendantes.**

Les synthèses en français s’appuient sur les comptes rendus, les protocoles, le journal de recherche et les rectifications ultérieures du projet Voynich Decrypt. Les fiches de 2025 résument le code ancien. Les conclusions sont celles du projet contributeur. Les travaux du dépôt d’Alex ont leurs propres corpus et contrôles. Les deux séries ne constituent pas une réplication commune.

Les notations GC, ZL et IT désignent des transcriptions du même manuscrit. Des feuillets réservés à l’évaluation dans une étude peuvent avoir servi auparavant. Les expériences ne partagent ni un seuil universel ni un dénominateur commun. Une absence de résultat documenté ne justifie pas d’écarter une piste.

Cette édition partage les méthodes, les résultats consignés et les limites, ainsi que [trois tableaux numériques](../comparaisons-2026-12/README.md) pour les comparaisons détaillées. Elle ne contient pas les transcriptions, les images, les clés candidates, les journaux privés ou les environnements d’exécution. Elle permet d’identifier les doublons et de contrôler les calculs indiqués dans les tableaux. Elle ne permet pas de relancer toutes les expériences.
