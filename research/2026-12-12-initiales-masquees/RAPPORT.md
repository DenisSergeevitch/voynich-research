# Peut-on retrouver le premier signe du Voynich ?

**12 décembre 2026 · Beinecke MS 408 · Étude locale sur les initiales masquées**

Le reste du premier groupe permet de retrouver 570 initiales sur 1 193 lignes ordinaires. Un modèle qui connaît la longueur et le contexte en retrouve 361. **On prédit mieux la forme écrite. Aucune clé essayée ne permet de lire un passage du manuscrit.** Les valeurs `q`, `o`, `y` désignent des signes transcrits en EVA. Aucune valeur sonore ne leur est attribuée.

[Plan initial](protocoles/01-plan.md) · [Méthodes en anglais](METHODS.md) · [Reproduire les résultats](REPRODUCTION.md) · [Origine et empreintes des fichiers](SOURCES.json)

## Ce qui a été mis à l’épreuve

L’étude prolonge les travaux sur les [débuts de ligne](../2026-12-26-debuts-de-ligne/) et les [procédés de copie](../2026-12-19-fabrication/) du [dépôt de départ](https://github.com/alxbouchard/voynich-research/tree/de4f5e72ddb645c4b6a31a8dc12ba9d9d33261af). Son numéro d’étape est local à cette étude. Les 21 notes de protocole conservent l’ordre des décisions. Il s’agit d’engagements locaux successifs. La question sur `qo`, les diagnostics de répétition et l’extension de la bibliothèque ont été choisis après de premiers résultats.

Le test initial répartit les bifeuillets selon les métadonnées IVTFF. Les volets, le recto et le verso d’un même bloc restent ensemble. Dans ZL, les 26 blocs d’apprentissage comptent 2 201 lignes P0 et les 22 blocs d’évaluation en comptent 1 649. Les autres travaux du projet ont déjà examiné ces pages. Les transcriptions ZL, IT et GC portent sur le même livre. Ces contrôles internes laissent ouverte la question de la validation indépendante. Voir le [partage](resultats/01-inventaire/split.json) et les [définitions IVTFF](https://www.voynich.nu/software/ivtt/IVTFF_format.pdf).

## 1. Combien de signes sont récupérés ?

| Transcription et emplacement | Cibles | Contexte et longueur | Avec le reste visible | Différence |
|---|---:|---:|---:|---:|
| ZL, lignes ordinaires | 1 193 | 361 | 570 | +209 |
| IT, lignes ordinaires | 1 345 | 405 | 647 | +242 |
| GC, lignes ordinaires | 1 224 | 407 | 567 | +160 |
| ZL, début de paragraphe | 225 | 96 | 98 | +2 |
| IT, début de paragraphe | 275 | 115 | 115 | 0 |
| GC, début de paragraphe | 248 | 93 | 98 | +5 |

Sur les lignes ordinaires ZL, 293 réponses s’améliorent et 84 se dégradent. Le gain net vaut 17,5 points, avec un intervalle descriptif de 14,5 à 21,4 points par rééchantillonnage des bifeuillets. La probabilité accordée au vrai signe progresse en moyenne de 0,679 bit par cible et sur chacun des 22 blocs. Le signe immédiatement visible suffit déjà à obtenir 558 réponses justes dans un contrôle ajouté après coup. Sur les 272 restes inconnus à l’apprentissage dans cette position, le modèle complet retrouve 138 initiales contre 58.

En tête de paragraphe, le test probabiliste franchit le seuil prévu. Pourtant les deux seules réponses qui changent d’état sont `tshol` sur f23r.6 et f23v.6, deux faces du même feuillet. Un modèle qui répond presque toujours `p` peut obtenir un résultat flatteur à cet emplacement. Les contrôles de copie sans message retrouvent eux aussi beaucoup d’initiales.

[Scores individuels ZL](resultats/03-manuscrit/ZL/P1-scores.csv) · [Synthèse](resultats/03-manuscrit/summary.json) · [Critères statistiques](resultats/03-manuscrit/statistical-gates.json) · [Simulations](resultats/04-simulations/summary.json) · [Rôle du voisin](resultats/05-diagnostics/ablation.json)

### Faut-il supprimer des initiales ?

Quand on retire `d`, `y` ou `s` en tête de ligne ordinaire, 17 sur 497 groupes suivants sont trouvés exactement, contre 8 en gardant l’initiale. L’ensemble des probabilités se dégrade de 0,182 bit par cas. En tête de paragraphe, retirer `p`, `t`, `k` ou `f` donne 5 contre 3 sur 167, avec une perte de 0,172 bit. Les essais artificiels montrent que ce test peut aussi manquer un ajout réel. Les éléments recueillis ne justifient aucune suppression automatique. [Étalonnage](protocoles/03-post-calibration.md) · [Prédictions](resultats/03-manuscrit/ZL/P2-scores.csv)

## 2. Quel rôle joue le q ?

À lui seul, `q` compte pour 103 des 209 gains nets. La relation entre la fin du groupe précédent et `qo` était déjà connue de [Prescott Currier](https://voynich.nu/extra/curr_main.html). Nous avons caché la présence de `q` devant `o`, en donnant la même base visible aux deux modèles. La finale précédente fait passer les réponses ZL exactes de 2 124 à 2 276 sur 3 236. Sur les 2 074 cas comparables de 237 catégories, le taux pondéré de `q` est de 63,5 % après `y` et de 31,8 % après les autres finales. Le gain ne se maintient pas aux interruptions par un dessin ou au changement de ligne. Les 20 simulations de copie passent aussi les deux contrôles de gauche, le générateur contenant déjà un lien entre `y` et `qo`.

**Le contre-exemple de f76r est utile pour toute future clé.** On lit `qokeey.okeey` à la ligne 16 et `qokeey.qokeey` à la ligne 19 selon ZL et IT. Sur 37 contextes répétés sur une même face, 7 comportent les deux variantes. Une règle entièrement déterminée par ces seuls indices échouerait sur au moins un cas de chaque contexte contradictoire. Il peut manquer un autre facteur. [Scores](resultats/08-q/ZL/Q-scores.csv) · [Lieux contradictoires](resultats/11-contradictions/ZL+IT-test.csv) · [Registre des vues](resultats/30-images/registre.json)

### Quatre lectures concurrentes

On fait successivement de `q` à l’initiale de `qo` une lettre, une marque muette, une partie d’une unité `qo` ou le signal d’un changement de table pour le reste du groupe. Les autres `q` restent des lettres. Sur huit paires de passages connus chiffrées de quatre façons, la convention prévue est retenue 28 fois sur 32. Quatre essais finissent en abstention. Dans cinq des 28 succès, plusieurs règles donnent la même chaîne et le choix de la plus simple reste conventionnel. Aucun des 24 leurres n’est accepté.

Seul le groupe A avec la référence latine réussit tous les contrôles exigés. Ses 325 lignes d’évaluation comprennent 201 débuts `qo` répartis sur 138 lignes. Les coûts ci-dessous utilisent **l’ensemble des lignes**, avec la clé fixée sur les pages d’apprentissage.

| Rôle de q | Coût moyen en bits | Avantage sur les lettres mélangées en bits |
|---|---:|---:|
| Lettre | 4,28 | 1,87 |
| Marque muette | 4,45 | 2,23 |
| Paire combinée | 4,37 | 2,03 |
| Changement de table | 4,59 | 2,38 |
| Seuils à satisfaire ensemble | au plus 3,50 | au moins 4,00 |

Aucune règle ne passe. Cela ne permet ni d’identifier la langue, ni de statuer sur les combinaisons qui ont échoué à l’étalonnage. [Protocole](protocoles/21-valeur-q.md) · [Contrôles](resultats/33-role-q/gates.json) · [Essai sur le manuscrit](resultats/34-q-transfert/verdicts.csv)

## 3. Une clé plus générale lit-elle la suite ?

On compare une table fixe et une seconde table activée pour tout le groupe qui suit une finale `y`. Plusieurs signes peuvent donner une même lettre. Le programme ignore les espaces du texte clair. On lui indique quelle langue de référence essayer. Le modèle de langue est distinct des passages chiffrés de contrôle.

| Passages chiffrés | Règle retrouvée | Lettres exactes | Leurres acceptés |
|---|---:|---:|---:|
| [Celse et Artusi](resultats/20-criteres/verdicts.csv) | 32/32 | 95 696/96 044 | 0/72 |
| [Recueils de recettes](resultats/23-recettes/verdicts.csv) | 32/32 | 95 527/96 120 | 0/16 |
| [Récits et énumérations bibliques](resultats/32-formules/verdicts.csv) | 32/32 | 95 998/96 080 | 0/16 |

Plusieurs essais réutilisent le même passage avec des conventions différentes. Huit témoins de copie viennent du pilote. Sur la première série, seules 10 chaînes sur 32 sont intégralement justes. Pour Esdras en italien, même avec plus de 99 % des lettres correctes, seuls 62,8 à 63,6 % des mots sont placés exactement. Sur les 648 lignes ZL du manuscrit, les huit croisements des deux notations, deux groupes et deux langues conduisent tous à l’abstention. L’optimisation peut manquer une clé. [Critères après pilote](protocoles/14-decision-avant-transfert.md) · [Huit décisions](resultats/21-lecture/verdicts.csv)

Retrouver les divisions de l’écriture est une autre difficulté. Un modèle qui apprend sans espaces restitue exactement 153 des 648 lignes. Un modèle entraîné sur des lignes espacées en restitue 272. La nature linguistique des groupes demeure inconnue. [Mesure des séparations](resultats/12-espaces/ZL/accuracy.json)

## 4. Ce que changent les textes de comparaison

La ligne f75r.38 commence par `qokeedy.qokeedy.qokedy.qokedy.qokeedy` selon ZL et IT. Un texte lisible peut aussi comporter une structure XXYYX. Les [essais de motifs](resultats/16-motifs/motifs.json) conservent les réussites et les échecs. Aucun quotient de répétition qui change sous une correspondance plusieurs-vers-un ne sert de borne absolue. Voir le [contre-exemple](resultats/14-repetitions/proof-by-example.json).

Si une unité donne toujours une lettre, 50 types de paires ne peuvent donner que 50 types de paires de lettres au maximum. Sur f107r, les 50 paires retenues garantissent 1 687 occurrences, sous les lectures ZL et IT admises. Le maximum sur les passages de longueur comparable dans 51 sources était de 1 610. À alignement fixe, au moins 39 substitutions de lettres auraient été nécessaires pour un de ces passages, car chacune peut toucher deux paires. Ce raisonnement suppose que les unités, l’ordre et la table restent fixés.

L’ajout volontaire de textes très répétitifs met cette conclusion en difficulté. Une fenêtre de Daniel 3 dans la [Vulgate clémentine](https://ebible.org/find/details.php?id=latVUC) atteint 1 864 et une d’Esdras 2 chez [Diodati](https://ebible.org/find/details.php?id=ita1885) atteint 1 697. **Les 18 dépassements sur 18 faces deviennent 0 sur 18** pour 50 paires, une table et les unités composées. Pour 20 paires, 3 sur 18 subsistent. Les autres découpages ont leurs propres résultats. Ces comparaisons ne proposent aucune origine biblique.

On a aussi vérifié les positions exactes des répétitions sur la plus longue ligne lisible commune aux deux lectures de chaque face. Aucun passage de cette bibliothèque ne respecte ces contraintes dans les deux sens testés avec les clés autorisées. Les 2 887 357 200 départs comptés se recouvrent largement. Ils n’excluent aucun texte extérieur à la collection. [Calcul de contrôle](resultats/25-verification/confirmed.csv) · [Bibliothèque élargie](resultats/31-bibliotheque/comparison.csv) · [Lignes retenues](resultats/31-bibliotheque/selected.csv) · [Fenêtres examinées](resultats/31-bibliotheque/windows.csv)

## 5. La prochaine preuve utile

Sur 11 094 signes masqués artificiellement, le système propose une réponse à partir de 0,85 dans 2 908 cas. Elle est exacte 2 737 fois, soit 94,1 %. Sur 527 hésitations réelles de ZL, 126 atteignent le seuil. Seules 99 sont appariables à IT et **50 concordent**. IT est un comparateur faillible. Le taux de 50,5 % mesure un accord conditionnel. Sur les 389 cas appariés à variantes, tous scores réunis, le premier choix ZL concorde avec IT 211 fois et le système 138 fois. Il n’y a aucune raison d’écraser le texte source. [Corrections de calcul](protocoles/18-corrections.md) · [Comparaisons](resultats/29-comparaison/comparison.csv)

J’ai inspecté dix-neuf régions sur quinze photographies, sans avis paléographique indépendant. L’opacité du support à f116r.10 empêche de confirmer `chdain` malgré l’accord du programme et d’IT. La fiche séparée présente seize régions codées à deux lecteurs potentiels. Pour préserver leur indépendance, leur donner uniquement la fiche. Conserver séparément leurs observations, les cas illisibles et les désaccords avant de consulter le registre. Les lecteurs n’ont pas encore participé. Cette sélection ciblée ne suffit pas à estimer un taux général d’erreur.

Une nouvelle règle de lecture devrait ensuite annoncer une suite entière de lettres et ses limites de mots sur du matériel indépendant, sans ajuster la clé aux réponses. Les pages ouvertes ici ne constituent plus une réserve aveugle. Une meilleure manière de transcrire un trait serait utile en elle-même. Elle laisserait encore à établir sa valeur et le sens du texte.
