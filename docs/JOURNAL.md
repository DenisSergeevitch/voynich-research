# Journal de recherche et corrections

Ce journal est rétrospectif. Il ne constitue pas un préenregistrement externe. Les protocoles et addenda d'origine restent les traces les plus précises de l'ordre des décisions.

| Étape | Décision ou correction |
|---|---|
| Phase 1 | Repartir de transcriptions authentifiées après constat que l'extrait de démonstration ne correspond pas à f1r. |
| Phase 2 | Conserver l'échec du score conditionnel initial ; documenter le passage au score conjoint après calibration. |
| Phase 3 | Réduire la portée de l'ancrage `okols`, dépendant d'un espace incertain. |
| Phases 5-6 | Détecter puis corriger une incohérence de redécoupage des unités. |
| Phases 7-8 | Séparer la réussite sur les espaces nets de l'échec de calibration sur les espaces incertains. |
| Phase 9 | Ajouter une correction de voisinage partagée après diagnostic du modèle initial. |
| Phase 10 | Arrêter l'application au manuscrit des familles qui échouent aux contrôles ; conserver le modèle final plus restreint et ses limites. |
| Phases 11-12 | Distinguer la reconnaissance des formes de la validation des significations ; conserver les désaccords entre règles et glossaire. |
| Phase 13 | Corriger le cas de distance à chaîne vide, les propositions mutantes et la conservation du meilleur état dans l'adaptation séquentielle. |
| Phase 15 | Conserver les quatre résultats défavorables aux transformations apprises. |
| Phase 16 | Identifier comme antérieur le rapprochement f116v/f104r ; ne pas revendiquer une découverte nouvelle. |
| Phase 17 | Déclarer postérieurs aux premiers résultats les diagnostics de mélange et l'extension vers `maria`. Régénérer les PNG dérivés tronqués à partir des données natives valides et vérifier les pixels. |
| Consolidation Git | Vérifier les archives sources ; récupérer la phase 5 dans la dépendance de phase 6 ; compresser sans perte les gros textes ; inventorier les fichiers binaires omis. |
| Phase 18 | Définir puis exécuter la piste des clés selon la position dans le mot. |
| Phases 19-51 | Voir le [bilan](BILAN.md) : contrôles sans message, calibrations de solveurs, audits de clés publiées. |
| 8 décembre 2026 | Resynchroniser README, BILAN, PHASES et PISTES avec les phases 18 à 51. |
| Étude du 8 décembre 2026 | Premier passage sans puissance : ajouter après coup un contrôle de puissance, un témoin apparié et un seuil de 20 occurrences, déclarés dans l'addendum avant le second passage. |

## Correction sur les dates des études de décembre

Les seize études effectuées les 8 et 9 décembre avec Claude portent des dates d’ordre allant du 8 décembre 2026 au 2 janvier 2027. Les dossiers gardent leurs noms pour conserver les liens. Cette convention ne s’applique pas aux deux études Codex ajoutées ensuite.

## 12 et 13 décembre 2026

- Le 12, [initiales masquées](../research/2026-12-12-initiales-masquees/RAPPORT.md). Le protocole initial, les 34 étapes, les extensions motivées par les premiers résultats et le [recalcul isolé](../research/2026-12-12-initiales-masquees/verification-isolee.json) restent séparés.
- Les 12 et 13, [unités de lecture](../research/2026-12-12-unites-de-lecture/RAPPORT.md). Les résultats exacts dépendent du répertoire. Le passage de 888 598 à 1 116 639 graphies rend les six formes initiales compatibles et oblige à élargir le contrôle. [Révision](../research/2026-12-12-unites-de-lecture/protocoles/78-retour-sur-deux-faces.md).
- Le 13, [mots et images](../research/2026-12-12-unites-de-lecture/images/RAPPORT.md). Le quatrième panneau des planches a d’abord montré f68r1.21 au lieu de f68r1.26. Le cadrage correct de `otor` a été vérifié sur la photographie puis les 26 zones ont été revues. [Contrôle](../research/2026-12-12-unites-de-lecture/images/CONTROLE_COUPES.md).
- Le 13, les [témoins artificiels de longueur](../research/2026-12-12-unites-de-lecture/images/CORRECTIONS.md) ont été corrigés. Leurs nombres changent dans les scénarios concernés. Les six fichiers des comparaisons réelles sont identiques après recalcul.
- Les [lectures des ovales](../research/2026-12-12-unites-de-lecture/lectures/RAPPORT.md) et des [motifs des bains](../research/2026-12-12-unites-de-lecture/images/VOISINAGE.md) séparent les réponses des agents IA de toute future expertise humaine. Le décompte provisoire des paires d’initiales avait oublié une page. La série administrée contient 34 fragments.
- Les vérifications des [étoiles](../research/2026-12-12-unites-de-lecture/images/ETOILES_RATTACHEMENTS.md), des [tiges multiples](../research/2026-12-12-unites-de-lecture/images/MULTIPLES.md), du [*Lapidario*](../research/2026-12-12-unites-de-lecture/images/lapidaire/RAPPORT.md) et de la [sensibilité du plafond lexical](../research/2026-12-12-unites-de-lecture/echelles/METHODE.md) font suite aux premiers résultats. Les hypothèses historiques restent exploratoires.
- Le [plan de récupération des grilles](../research/2026-12-12-unites-de-lecture/grille/PLAN.md) a précédé la mesure. Un curseur de lecture réutilisait des passages entre plans. Correction, vérification des intervalles puis nouvel étalonnage avant le transfert. Aucun gain avec les 22 parcours. [Bilan de clôture](../research/2026-12-12-unites-de-lecture/BILAN_FINAL.md).
- [Vérification finale](../research/2026-12-12-unites-de-lecture/replay-01-88.json). Après arrêt d’une première préparation sur une archive de textes latins manquante dans le cache, une nouvelle copie à entrées restreintes reproduit 667 fichiers sur 667 pour les étapes 1 à 88. Le [guide](../research/2026-12-12-unites-de-lecture/REPRODUCTION.md) distingue ce recalcul des contrôles des dessins et des grilles. Les 34 étapes de la première étude ont reproduit 522 fichiers sur 522.
- Les étapes des deux études ne changent pas la numérotation des 51 phases. Les contrôles de reproduction ne remplacent pas une vérification scientifique indépendante.

## Règle pour les prochaines contributions

Conserver les hypothèses abandonnées, expliquer chaque changement de protocole, enregistrer les versions et graines, distinguer les résultats calculés des interprétations et réserver des données avant d'ajuster les clés. Toute traduction proposée doit fournir une règle reproductible, des prédictions hors ajustement et des vérifications linguistiques indépendantes.
