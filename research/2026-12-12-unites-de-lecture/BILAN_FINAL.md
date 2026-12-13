# Où s’arrête le déchiffrement du Voynich ?

**Bilan des travaux des 12 et 13 décembre 2026 · Beinecke MS 408**

**Je déclare forfait pour le déchiffrement avec les preuves disponibles.** Je ne sais lire aucun passage du manuscrit. Nous avons identifié des régularités de l’écriture et mis plusieurs explications en défaut. Aucune règle n’a fourni une lecture continue vérifiable sur des pages tenues à l’écart de sa construction.

[Les expériences antérieures](../../docs/BILAN.md) · [Journal des corrections](../../docs/JOURNAL.md) · [Photographies](images/RAPPORT.md) · [Calculs reproductibles](REPRODUCTION.md) · [Fiche de lecture sans les réponses](lectures/ESSAI.md)

## 1. Ce que nous avons effectivement testé

Ce bilan porte sur deux études ajoutées après les 51 phases et les études précédentes. Leurs 34 et 88 étapes comprennent la préparation des sources, des contrôles et des corrections. Elles ne représentent pas 122 découvertes indépendantes. Certaines questions étaient déjà connues. Les tests nouveaux et les reprises sont distingués ci-dessous.

| Question | Épreuve et résultat | Portée |
|---|---|---|
| Peut-on retrouver un signe caché ? | Sur 1 193 lignes ordinaires de ZL, le contexte et la longueur rendent 361 initiales exactes. Avec le reste du premier groupe, on en retrouve **570**. Le seul signe voisin en donne déjà 558 dans une vérification ajoutée ensuite. [Initiales masquées](../2026-12-12-initiales-masquees/RAPPORT.md) | L’écriture contient des dépendances locales. Des imitations sans message reproduisent une partie de ces effets. |
| Une table change-t-elle après un groupe finissant en `y` ? | Le choix entre une et deux tables est retrouvé dans trois séries de 32 essais construits. Sur la première, seuls 10 passages sur 32 sont exacts en entier. Les huit essais sur 648 lignes ZL aboutissent à une abstention. [Décisions](../2026-12-12-initiales-masquees/resultats/21-lecture/verdicts.csv) | Reconnaître la famille du procédé ne garantit pas le contenu. Les essais réutilisent des passages. |
| Chaque signe pourrait-il donner de zéro à trois lettres, en ignorant les espaces ? | Le solveur accepte **79 sur 80** messages de contrôle et rejette les 60 leurres. Il rend le passage entier lettre pour lettre dans **43 cas sur 80**. Aucune des 15 configurations admises sur le Voynich ne passe. [Solveur et contrôles](RAPPORT.md) | Échec du transfert des modèles calibrés. La recherche peut manquer une clé. |
| Une grille brouille-t-elle les signes à travers plusieurs mots ? | La largeur et le sens sont retrouvés **528 fois sur 528** sur 24 passages. Aucune alerte sur 73 témoins négatifs. L’ordre écrit gagne dans les deux transcriptions et les deux catégories de Currier. [Protocole et résultats](grille/RAPPORT.md) | Forte objection aux 22 parcours fixes par ligne pour une prose comparable aux témoins. Aucune lettre de clair n’est déduite. |
| Jusqu’où peut aller une table fixe respectant les espaces ? | Pour 826 formes récurrentes de B, le maximum sous couverture lexicale intégrale est **113 graphies**. Avec une seule forme source hors inventaire, un exemple monte à **128**. [Décompte](RAPPORT.md) · [Sensibilité](echelles/METHODE.md) | Borne exacte dans le premier cadre. Le second nombre est une possibilité, son maximum reste inconnu. |
| Les signes prédisent-ils le dessin sur un autre bifeuillet ? | Dans les bains, 41 paires sur 63 sont bien classées. Parmi 2 250 redistributions à panneau et longueur conservés, 449 font au moins aussi bien. Le contrôle séparé de quatre motifs ne confirme aucune désignation. [Étiquettes](images/RAPPORT.md) · [Contrôle masqué](images/VOISINAGE.md) | Peu de supports physiques. Les classes éditoriales et le voisinage visuel décrivent deux choses différentes. |
| Le dessin coupe-t-il certains mots ? | Deux jonctions attestées ailleurs parmi 229 interruptions appariées, pour 2,79 attendues. À 10 % de vrais mots coupés introduits, le test n’en détecte l’effet que dans **16 séries sur 500**. [Étalonnage](images/LIMITE_JONCTION.md) · [Plusieurs tiges](images/MULTIPLES.md) | Test trop peu sensible pour exclure les coupures occasionnelles. |
| Les légendes zodiacales conservent-elles un nom par pierre du *Lapidario* ? | Reprise d’une question publiée en 2016. Les sept répétitions introduites dans un exemple construit sont détectées. Deux répétitions nécessaires manquent dans les relevés réels, même en accordant les lectures douteuses. [Texte, rangs et limites](images/lapidaire/RAPPORT.md) | Réfute une correspondance littérale précise. Le contrôle vérifie le comptage. Il n’établit aucune filiation historique. |
| Peut-on régler un conflit de lecture avant de chercher une clé ? | Comparaison d’un OCR externe avec 1 820 positions, dont 1 204 comparables, puis deux lectures IA masquées de 34 fragments. Chacune retrouve 20 témoins sur 22 avec deux abstentions. Le critère annoncé ne tranche pas f106r.45. [Rapport](lectures/RAPPORT.md) | Ni les transcriptions ni les lecteurs IA ne sont des expertises indépendantes du manuscrit original. |

## 2. Les exclusions les plus solides

**Les tables fixes sous conditions explicites.** Nous prenons 26 unités graphiques, des valeurs fixes éventuellement muettes, un mot non vide par groupe et 1 116 639 graphies de référence, surtout latines et italiennes. Les 826 formes occupent 8 790 positions. Deux calculs partant du même ensemble de 8 036 tables intermédiaires donnent le plafond de 113. Les 627 blocs de textes lisibles comptent au moins 1 087 graphies aux mêmes positions. Si chacun choisit ses propres mots récurrents, le minimum descend à 566. Ces blocs viennent de 88 documents et ne sont pas indépendants. Une clé de cette famille qui prétendrait restituer 114 mots écrits distincts ou plus, tous dans l’inventaire, est incompatible avec les données. **Les 113 sorties ne sont pas des mots traduits.**

**Deux lectures séduisantes échouent sur leurs voisins.** Une analyse italienne donne `si sia sia` sur f106r.2. Dans le passage proposé, elle oblige à lire `ella` avant et `immonda` après. Les valeurs déjà attribuées aux signes interdisent les deux prédictions. À f84v.22, `XI XII XIII` ne se prolonge pas non plus. Sur 263 201 prédictions distinctes admissibles, aucune suite de quatre ou cinq mots n’est retrouvée dans les sources de cette recherche. [Registre des voisins](resultats/84-voisinage/tests.csv)

**Une prédiction textuelle tirée des bains.** Sur f83v.11 et f78r.15, `okchdy` ou `qokchdy` précède `qokedy`. Sur les autres bifeuillets, aucune des 32 suites lisibles ne donne ce successeur. La règle obligatoire est réfutée. Un effet faible serait difficile à voir avec cet effectif. [Toutes les suites](images/suite/all.csv)

**Une liste historique avec noms inchangés.** Dans le [Cancer du *Lapidario*](https://www.cervantesvirtual.com/obra-visor/lapidario--0/html/001a37de-82b2-11df-acc7-002185ce6064_4.html), cinq degrés partagent le nom de base *adehenich*. Le maximum possible du Voynich est quatre, dont deux places incertaines. Aucun mot n’occupe à la fois deux places dans le [Taureau](https://www.cervantesvirtual.com/obra-visor/lapidario--0/html/001a37de-82b2-11df-acc7-002185ce6064_3.html) et trois dans la Vierge comme l’exigerait *aliaza*. Ces deux conditions ne dépendent pas du départ ou du sens de lecture. Elles supposent un nom entier conservé dans chaque légende. Les noms de variétés, les formes fléchies et les abréviations échappent à cette conclusion.

Une exclusion peut aussi tomber. Avec un premier répertoire, six formes excluaient toutes les tables étudiées sans signe muet. Une fois l’inventaire élargi, **69 tables** les acceptaient. Les [deux résultats](RAPPORT.md) sont conservés. C’est une raison de donner le domaine exact de chaque conclusion.

## 3. Les quatre mots et les dessins

| Mot proposé | Ce que l’image et le texte donnent | Difficulté décisive |
|---|---|---|
| Femme | [f83v.34](https://collections.library.yale.edu/iiif/2/1006225/1820,1780,827,743/full/0/default.jpg) et [f78r.2](https://collections.library.yale.edu/iiif/2/1006214/1430,125,680,570/full/0/default.jpg) portent `okchdy`. Les deux fenêtres montrent une ouverture. Une seule montre une figure dans le rayon fixé. | On voit aussi une ouverture dans 20 autres fenêtres. Les deux exemples ont inspiré l’idée. Il manque un cas indépendant. La posture ou le contour du ventre ne détermine ni une grossesse ni le sens d’un signe. |
| Étoile | `otor` est [au bord d’une étoile](https://collections.library.yale.edu/iiif/2/1006196/266,1773,279,210/full/0/default.jpg) et [dans la première ligne du même panneau](https://collections.library.yale.edu/iiif/2/1006196/1430,376,515,190/full/0/default.jpg). | Les 48 légendes stellaires simples concordantes sont toutes différentes. Les conclusions sur la taille des étoiles dépendent du [rattachement choisi](images/ETOILES_RATTACHEMENTS.md). |
| Plante | `otoldy` revient près de trois fragments sur 130. [Exemples et photos](images/RAPPORT.md) | C’est déjà la légende entière la plus fréquente de cet ensemble. Un nom générique présent dans la prose ou sous différentes formes reste possible. |
| Racine | [Sur f65r](https://collections.library.yale.edu/iiif/2/1006190/357,2145,1978,1558/full/0/default.jpg), `dam` figure au-dessus d’une base renflée. | Dans la prose recensée, on le retrouve sur 1 des 19 faces à base renflée et sur 12 des 36 autres, avec 30 indécises. Cette comparaison vise le renflement, pas toutes les racines. |

**On peut donc associer un groupe écrit à un endroit précis du dessin.** Pour savoir ce qu’il nomme, il faudrait pouvoir choisir entre plusieurs objets visibles, une propriété, une action, un nom propre ou un renvoi, puis réussir ailleurs avec la même règle.

## 4. Verdict et règle d’arrêt

Mon verdict le plus prudent est celui d’un **système graphique fortement structuré**. L’ordre local et la position dans la ligne rendent une partie des signes prévisible. Une prose latine ou italienne simplement dissimulée par les procédés testés explique mal les résultats. Les [simulations du dépôt](../2026-12-30-formes-uniques/RAPPORT.md) montrent aussi que la copie avec variations peut fabriquer des régularités sans message et laisser des écarts mesurables. Je ne peux départager une écriture porteuse de langue, un code spécialisé et une production réglée dépourvue de texte continu récupérable. Je n’ai aucun moyen ici d’en déduire l’intention de l’auteur.

### L’hypothèse que je privilégie

Si je devais choisir un point de départ pour lire ce système, je donnerais la priorité à une **notation où certains signes aident à enchaîner ou à former les groupes**. Un groupe pourrait par exemple contenir un noyau qui désigne une chose et une marque qui varie avec son contexte. Cela expliquerait comment le même référent pourrait être écrit de plusieurs façons. Je ne sais encore attribuer un sens à aucun de ces noyaux. La fonction d’une marque pourrait aussi être purement graphique.

Le cas le plus parlant est la [présence de `q` devant `o`](../2026-12-12-initiales-masquees/RAPPORT.md). C’est une relation déjà connue de [Currier](https://voynich.nu/extra/curr_main.html). On masque `q` et on compare les groupes qui ont le même reste. On tient compte du groupe de Currier, du scribe, de la section et de la place en fin de ligne. Sur [2 074 positions réparties en 237 catégories](../2026-12-12-initiales-masquees/resultats/08-q/ZL/results.json), le taux pondéré de `q` atteint **63,5 % après `y` contre 31,8 % après les autres finales**. L’avantage prédictif ne se maintient pas aux changements de ligne ou aux interruptions par un dessin.

La tentation serait d’en faire une règle de lecture automatique. Le [folio 76 recto](../2026-12-12-initiales-masquees/resultats/11-contradictions/ZL+IT-test.csv) montre pourquoi elle échoue. ZL et IT donnent `qokeey.okeey` à la ligne 16 et `qokeey.qokeey` à la ligne 19. Le premier groupe est le même et le groupe suivant garde la suite `okeey`. Pourtant `q` change. Sur 37 contextes répétés d’une même face dans le lot de contrôle, 7 admettent les deux versions. Nous avons [essayé de traiter](../2026-12-12-initiales-masquees/protocoles/21-valeur-q.md) `q` comme une lettre, une marque muette, une partie d’une unité `qo` ou le signal d’un changement de table. Seul le modèle latin du groupe A était suffisamment calibré pour le transfert. [Les quatre propositions y échouent](../2026-12-12-initiales-masquees/resultats/34-q-transfert/verdicts.csv).

**La meilleure objection à mon hypothèse** vient des simulations de copie. Une règle de fabrication sans message qui inclut déjà une dépendance entre `y` et `qo` peut reproduire le signal. La comparaison démontre que le signal n’est pas propre à une lecture porteuse de sens. Elle ne prouve pas comment le livre a été fabriqué. Une preuve plus convaincante serait de nommer à l’avance un objet identifiable par une source extérieure et de prévoir les variantes de son nom, avant de dévoiler les inscriptions.

### Pourquoi arrêter les essais

Je m’arrête pour trois raisons.

1. Les hypothèses encore assez précises pour faire une prédiction différente ont été confrontées à leurs témoins. Quand le contrôle positif manque de sensibilité, la question reste ouverte.
2. Les mêmes pages ont servi à de nombreuses recherches. D’autres découpages, dictionnaires, seuils ou permutations choisis à la vue des résultats multiplieraient les coïncidences possibles. Ils ne fourniraient pas le contrôle indépendant qui manque.
3. Aucune ancre disponible n’impose un sens à un groupe de signes. Il faudrait un passage parallèle authentifié, une lecture externe qui tranche une ambiguïté décisive, ou une clé complète déjà fixée qui prédit un passage entier sans retouche et reçoit une confirmation indépendante.

Le périmètre de cet arrêt est celui de cette recherche et de ses sources. Il ne s’agit pas d’une démonstration que le manuscrit est indéchiffrable. Les [protocoles](protocoles/), [données](resultats/) et [corrections](images/CORRECTIONS.md) permettent de remettre ce verdict en cause sur des preuves vérifiables.

## Vérification du bilan

Une nouvelle exécution isolée des deux études a reproduit [522 fichiers sur 522](../2026-12-12-initiales-masquees/verification-isolee.json) puis [667 fichiers sur 667](replay-01-88.json). Les 39 et 73 tests automatisés passent sur une copie propre du code. Les comparaisons des grilles, des figures et des lectures sont vérifiées séparément. Les mêmes données et les mêmes jugements visuels restent à leur origine. [Mode d’emploi](REPRODUCTION.md) · [Contrôle des chiffres](audit_bilan.py)
