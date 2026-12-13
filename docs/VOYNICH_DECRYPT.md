# Voynich Decrypt • Recherches déjà menées

Contribution externe de [DenisSergeevitch](https://github.com/DenisSergeevitch), avec l’aide de Codex · 13 décembre 2026

**[Ouvrir le catalogue](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/README.md)** · [Chercher dans le CSV](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/catalogue.csv) · [Voir les corrections](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/corrections.md)

Pour vérifier si une piste a déjà été essayée, chercher son nom ou sa méthode dans le CSV. Chaque ligne donne le périmètre du test, son résultat et sa limite. Avant de reprendre une conclusion, consulter les corrections, en particulier pour le classement des herbiers et les chiffres homophoniques.

Le catalogue rassemble **513 dossiers de recherche**, une vérification documentaire sur le rapport de Yale et 27 scripts exploratoires de 2025. Les 541 fiches incluent des reprises, des projets et des essais techniques. Plusieurs utilisent les mêmes feuillets. Trois dossiers sont signalés sans résultat vérifiable. Aucun déchiffrement n’a été validé.

| Piste envisagée | Dossiers à consulter |
|---|---|
| Retrouver une clé ou une langue | [Chiffres et décodeurs](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/chiffres.md) · [Langues et lexiques](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/langues.md) · [Premières campagnes](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/campagnes.md) |
| Déterminer ce qui constitue un groupe et comment les groupes s’enchaînent | [Signes et segmentation](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/groupes.md) · [Ordre et position](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/ordre.md) |
| Tester une fabrication par copie ou comparer des générateurs | [Copie et mémoire](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/copie.md) · [Étalonnage et réplications](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/validation.md) |
| Relier les inscriptions aux dessins ou aux tracés | [Légendes et référents](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/legendes.md) · [Images et mesures physiques](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/images.md) |
| Retrouver un corpus ou une première tentative | [Sources et provenance](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/sources.md) · [Scripts de 2025](https://github.com/DenisSergeevitch/voynich-research/blob/716b34fc05c3e28bf3bee30aa73442a2103f8cca/catalogue-voynich/archive-2025.md) |

Les liens visent une révision fixe du dépôt du contributeur. Les fiches synthétisent les comptes rendus du projet. Les trois tableaux de mesures concernent les deux exemples ci-dessous. Les textes sources, les images et les programmes d’exécution ne sont pas inclus.

## Comparaison avec les essais Naibbe

**Le solveur lit-il mieux le Voynich que les mêmes groupes en ordre aléatoire ?** Avec la structure de Naibbe connue et la clé cachée, le solveur a retrouvé exactement plus de 96 % des groupes réservés dans chacune des 64 simulations positives. Sur le Voynich, son avance sur le meilleur mélange est restée sous le seuil fixé avant la validation. Aucune lecture n’a été retenue.

### Ce qui diffère de l’étude du 8 décembre

Dans [l’étude du dépôt](../research/2026-12-08-message-ou-generateur/RAPPORT.md), le découpage automatique construit l’inventaire. Dans cet essai externe, le solveur connaît les groupes de signes possibles et leurs rôles dans le [chiffre Naibbe](https://github.com/greshko/naibbe-cipher/tree/f2675ec5dd275268bc64dd48ea64fc0e0e9827a2). Il doit encore retrouver le découpage et les affectations aux lettres. Les deux expériences ne permettent donc pas d’isoler l’effet de la longueur du texte.

Les simulations utilisent de 15 235 à 15 421 **groupes chiffrés** pour ajuster la clé. Cette unité diffère des lettres du texte clair. Un groupe réservé compte comme exact si toutes ses lettres sont retrouvées. Plusieurs essais reprennent des extraits des mêmes œuvres.

| Texte chiffré | Sans effacement de frontières | Avec 3 % de probabilité d’effacement |
|---|---:|---:|
| Latin, exactitude minimale sur 16 essais par colonne | 96,35 % | 96,67 % |
| Italien, exactitude minimale sur 16 essais par colonne | 99,86 % | 99,84 % |

Les 64 essais dépassent aussi le seuil de gain indiqué ci-dessous. Aucun des 128 témoins où l’ordre des groupes est mélangé dans chaque page ne le dépasse.

### Quel témoin décide du résultat sur le Voynich ?

Sur 162 pages de la transcription GC2a, 40 feuillets physiques servent à ajuster la clé et 40 autres à évaluer le résultat. Chaque mélange reçoit le même budget pour rechercher sa propre clé et son découpage. Le coût le plus bas gagne.

| Texte ou modèle | Bits sur les 80 430 signes réservés |
|---|---:|
| Ordre observé | 299 813,09 |
| Meilleur des huit mélanges dans les pages | 300 617,81 |
| Substitution homophonique statique | 502 728,72 |

Le gain paraît considérable face à la seule substitution statique. Face au meilleur mélange, il tombe à **0,01001 bit par signe**, sous le seuil empirique de **0,02335** établi sur 32 témoins de développement. Des analyses antérieures ont déjà utilisé ces pages.

## Une copie peut accompagner un message

Un témoin simple pour les [essais de fabrication](../research/2026-12-19-fabrication/RAPPORT.md) consiste à ajouter après chaque groupe chiffré une copie dont seule l’initiale avance d’un cran. Ainsi, `oxqh phu` devient `oxqh pxqh phu qhu`. Vérifier puis retirer les groupes pairs permet de retrouver le texte chiffré intact.

Un essai séparé mesure le surcoût de prédiction quand on masque un groupe antérieur qui diffère de la cible par une insertion, une suppression ou une substitution. Le témoin masque un autre groupe de longueur identique, de fréquence et de distance voisines. Les neuf sources avec copies ajoutées franchissent le seuil de copie et restent exactement décodables après normalisation. Les neuf simulations de copie locale sans message franchissent aussi ce seuil. Ce seul critère ne permet donc pas d’écarter un message. La validation globale a échoué sur les témoins à morphologie riche. Ce test de masquage n’a pas été appliqué au manuscrit.

[Tableaux par essai, calcul des seuils et autres résultats du projet externe](https://github.com/DenisSergeevitch/voynich-research/tree/3348cab5afb497debc1db4f7171e20a8da684492/comparaisons-2026-12) · Les données permettent de vérifier les marges et les taux de réussite sans relancer les modèles.
