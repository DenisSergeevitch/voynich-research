# Jusqu’où peut-on lire le Voynich avec une table fixe ?

**12 et 13 décembre 2026 · 88 étapes de calcul et une étude des dessins · Beinecke MS 408**

[Bilan final de la recherche](BILAN_FINAL.md) · [Les quatre mots proposés par Alex, avec les photos](images/RAPPORT.md) · [Méthodes et limites](METHODS.md) · [Reproduction](REPRODUCTION.md) · [Protocoles](protocoles/) · [Résultats par étape](resultats/) · [Étude précédente](../2026-12-12-initiales-masquees/RAPPORT.md)

**Aucun passage n’est déchiffré.** Le résultat le plus contraignant concerne une famille précise de clés. Sur 826 formes du manuscrit, même en laissant des signes muets, la meilleure table de cette famille ne peut produire que **113 mots écrits différents** si tous doivent figurer dans notre répertoire. Il faut donc expliquer pourquoi tant de formes différentes se liraient de la même façon, ou changer au moins une hypothèse du modèle.

Pour le lien entre texte et dessin, un exemple concret est [l’inscription à droite d’une étoile](https://collections.library.yale.edu/iiif/2/1006196/266,1773,279,210/full/0/default.jpg), également visible dans [la première ligne du même panneau](https://collections.library.yale.edu/iiif/2/1006196/1430,376,515,190/full/0/default.jpg). Deux transcriptions donnent `otor` aux deux endroits. Cette localisation est utilisable pour éprouver une lecture future. Elle ne suffit pas à donner à `otor` le sens « étoile ».

## 1. Quelle hypothèse est mise en difficulté ?

Nous partons de la prose de la catégorie B de Currier. Nous gardons 10 732 positions où les éditions ZL3b et IT2a concordent selon les règles de l’étude. Ce registre couvre 80 faces ou panneaux et 20 bifeuillets. Les 826 formes à plusieurs unités présentes sur au moins deux bifeuillets y occupent 8 790 positions. Les résultats ne portent ni sur toutes les graphies du livre ni sur un échantillon historiquement aveugle. [Registre localisé](resultats/31-reperes/positions.csv) · [Effectifs](resultats/31-reperes/summary.csv)

Chaque unité graphique parmi 26 reçoit une suite fixe de lettres, éventuellement vide. Deux signes peuvent avoir la même valeur. La table doit produire **un mot non vide par groupe**, sans déplacer les séparations. L’ordre des signes est essayé dans les deux directions. Les 826 résultats doivent tous figurer dans un répertoire de 1 116 639 graphies normalisées issues surtout de collections latines et italiennes. Il comprend des graphies rares, des erreurs et des nombres romains. Il laisse aussi de côté des mots possibles.

| Ensemble requis | Tables admissibles, deux directions comprises | Diversité maximale |
|---|---:|---:|
| 85 formes répétées utilisant sept unités | 8 036 | 41 |
| Les 170 formes à plusieurs unités du même alphabet | 1 450 | 31 |
| 826 formes répétées utilisant 26 unités | 1 080 069 881 387 701 315 795 450 197 | **113** |

Le nombre de tables augmente avec les libertés laissées aux signes rares. Le calcul les compte par familles et ne prétend pas les avoir déroulées une par une. Deux algorithmes partent des mêmes 8 036 tables à sept unités. Ils vérifient séparément les prolongements à 26 unités et retrouvent le même total et le même maximum. Les deux ordres atteignent 113. Aucune solution sur 826 n’utilise moins de deux signes muets. Il ne s’agit ni d’une probabilité, ni de 113 mots identifiés. [Sept unités](resultats/85-nuls/summary.csv) · [Décompte à 26](resultats/86-plafond/counts.csv) · [Exemples atteignant le maximum](resultats/86-plafond/example.csv) · [Second calcul](resultats/87-controle/counts.csv)

**Comparaison à des textes lisibles.** En gardant les mêmes 8 790 emplacements dans 627 blocs de comparaison, le moins divers contient 1 087 graphies différentes. Ces blocs proviennent de 88 documents lus avec deux conventions de découpage. Les empreintes des séquences retenues en distinguent 601. Même si l’on choisit les 113 mots les plus utiles à chaque bloc après avoir lu les réponses, ils couvrent au maximum 5 934 positions, soit 67,5 %. Le minimum de diversité et la meilleure couverture se trouvent dans le même bloc du Lévitique italien. Une fonction déterministe sur 826 formes donne de toute façon au plus 826 sorties. C’est le resserrement de cette borne à 113 qui dépend du répertoire et des hypothèses de la table. Cette comparaison donne une échelle. Elle n’est applicable qu’avec des limites de mots conservées et une couverture complète du lexique. Une nomenclature, une abréviation dépendante du contexte, des valeurs conditionnelles ou une autre langue pourraient échapper à cette contrainte. [Détail des 627 blocs](resultats/88-echelle/passages.csv) · [Lecture des résultats](resultats/88-echelle/summary.csv)

**Limite de sélection.** Dans la comparaison précédente, on impose aux témoins les emplacements sélectionnés sur le Voynich. Si chaque bloc sélectionne au contraire ses **propres** mots répétés sur plusieurs bifeuillets simulés, il reste 566 à 1 299 graphies pour 6 392 à 9 930 positions. Sur 627 blocs, 98 comptent alors 826 graphies ou moins. Le contraste avec 113 subsiste et la comparaison avec 826 dépend clairement du mode de sélection. [Les deux conventions et les blocs contigus](resultats/55-echelle/passages.csv).

**Que change une exception ?** Avec une seule forme source absente du répertoire, une table atteint déjà 128 graphies, dont une hors du répertoire à trois positions. Le plafond exact sous couverture intégrale ne peut donc pas être appliqué aux lectures qui autorisent des exceptions. [Calcul, certificats et limites](echelles/METHODE.md)

## 2. Pourquoi une belle coïncidence peut disparaître

Une première comparaison sur six graphies, `qokchedy`, `cheody`, `qokchey`, `ykedy`, `kchdy` et `okeody`, imposait une valeur non vide à chacun des sept signes. Les six représentent 95 occurrences repérées. Sur 888 598 entrées, 1 374 tables passent les cinq dernières et toutes échouent sur `qokchedy`, la première de cette liste. Dans le fichier de calcul, `first_five` désigne les cinq contraintes évaluées avant la vérification de `qokchedy`. [Certificat pour ce répertoire](resultats/34-certificat/certificate.json)

Après extension à 1 116 639 graphies, **69** tables passent les six. Il serait donc incorrect de conserver la première exclusion sans préciser le dictionnaire. Onze passent les 28 formes fréquentes, en n’utilisant que des lettres de la numération romaine. Aucune de ces onze ne passe les 85 formes répétées. En séparant la ponctuation dans les nouvelles sources, les onze disparaissent. Par exemple, `xixiii` vient de l’en-tête [XI-XIII chez Sénèque](https://github.com/cltk/lat_text_latin_library/blob/76229acaf02efd1964ac32009408a90b6f279758/sen/seneca.ep11-13.txt#L1). [Extension](resultats/77-deux-faces/counts.csv) · [Sensibilité aux séparations](resultats/82-segmentation/sensitivity.csv) · [Révision consignée](protocoles/78-retour-sur-deux-faces.md)

**L’épreuve des mots voisins.** 5 246 propositions, en comptant les recouvrements entre modèles, ont été appliquées à 296 séquences distinctes issues de 341 fenêtres, avec deux ordres des groupes. Sur 3 105 632 combinaisons, 2 239 976 sont admissibles. Parmi les 263 201 prédictions distinctes admissibles, 1 583 apparaissent dans les sources. Aucune suite de quatre ou cinq mots ne s’y retrouve. Deux cas en B montrent pourquoi lire trois mots ne suffit pas.

| Manuscrit | Rapprochement trouvé | Ce qui échoue |
|---|---|---|
| [f106r.2, groupes 8 à 10](https://collections.library.yale.edu/iiif/2/1006260/1339,190,975,216/full/0/default.jpg) · `ched chedy chedy` | `si sia sia` dans le Lévitique italien, avec un crochet et une virgule dans l’original | Le mot précédent devrait donner `ella`, le suivant `immonda`. Les signes déjà attribués interdisent les deux, y compris avec la variante du groupe précédent. |
| [f84v.22, groupes 7 à 9](https://collections.library.yale.edu/iiif/2/1006227/1400,1650,879,243/full/0/default.jpg) · `okedy okey dy` | `XI XII XIII` en ordre inverse avec une table qui efface un signe | Les listes de nombres fournissent de nombreuses occasions de coïncider. Aucun prolongement compatible sur les mots adjacents. |

[Comptages](resultats/83-passages/summary.json) · [Triplets](resultats/83-passages/long.csv) · [Localisations dans les éditions](resultats/84-voisinage/locations.csv) · [Prédictions des voisins](resultats/84-voisinage/tests.csv). Ces exemples sont choisis après l’examen des correspondances.

## 3. Les méthodes peuvent-elles lire des messages connus ?

Un second essai abandonne les limites des mots à l’intérieur des lignes. Un solveur cherche des tables mêlant des valeurs de zéro à trois lettres, homophones compris. Après le pilote, 16 paires de passages latins et italiens servent à fabriquer 80 cas à lire et 60 leurres. Ils partagent les ouvrages et des chaînes. Le solveur connaît les limites des lignes.

- Il accepte 79 des 80 cas du modèle et rejette les 60 leurres. L’acceptation mesure la plausibilité du transfert.
- La restitution lettre à lettre de tout le passage est parfaite dans **43 des 80** cas. On compte 8 272 lignes exactes sur 8 390 avant séparation, puis 4 687 avec tous les espaces corrects.
- Les contrôles n’autorisent que 15 des 20 configurations prévues sur le manuscrit. **Aucune des 15** ne passe. Quatre sont fermées par les contrôles et une est redondante.

[Fabrication des cas](protocoles/05-encodage.md) · [Décisions avant transfert](protocoles/08-transfert.md) · [Vérité et scores](resultats/04-validation/scores.csv) · [Leurres](resultats/05-decision/decisions.csv) · [Échecs sur le livre](resultats/06-transfert/scores.csv)

**Une autre question porte sur l’ordre des signes.** Le [test d’une grille sur chaque ligne](grille/RAPPORT.md) retrouve la largeur et le sens dans 528 configurations construites sur 24 passages. Sur le manuscrit, l’ordre observé permet de mieux prévoir la suite que chacune des 22 grilles testées dans ZL et IT, pour A et B. Cette conclusion porte sur une classe limitée de transpositions.

## 4. Quels signes méritent d’être relus ?

**L’initiale de f106r.45.** ZL et IT donnent `okain.okain`. Une autre transcription, GC, distingue `ohan.ahan`. Le second ovale ressemble à un `a` dans 17 réglages sur 17 du lecteur d’images. Une des localisations automatiques du premier mot tombe dans le groupe précédent. Le lecteur se trompe parfois devant `k` et nous manquons de vrais témoins `ak`. Conserver les deux hypothèses. Une correction du second mot ne changerait pas les 826 types retenus. [Audit des coordonnées et cas difficiles](protocoles/73-retour-aux-images.md)

![Deux groupes au milieu de la ligne centrale de f106r.45, Yale, Beinecke MS 408](https://collections.library.yale.edu/iiif/2/1006260/526,3010,735,205/full/0/default.jpg)

**Les courbes et les barres.** Dans [f46r.10 et f46r.12](protocoles/52-lecture-visuelle.md), la petite barre relie deux courbes différentes. Le lecteur automatique hésite puis se trompe là où le détail est visible. À [f55v.2](https://collections.library.yale.edu/iiif/2/1006183/2020,427,492,196/full/0/default.jpg), cinq transcriptions conduisent à `okeody`, un tracé extérieur à `okeady`. Un déplacement de deux pixels suffit parfois à faire changer l’avis. L’alignement de coordonnées et une relecture indépendante restent deux opérations distinctes.

**Le `e` et le prochain `q`.** À contextes appariés sur 456 positions, le passage au groupe suivant commençant par `q` est plus fréquent d’environ 20,6 points quand le `e` étudié est présent. Le sens s’inverse sur 154 autres positions hors de l’ensemble initial. En réapprenant les variantes sur les seuls bifeuillets d’entraînement, un modèle passe de 1 017 à 1 032 réponses correctes sur 1 583. Le gain de score probabiliste n’est pas robuste (fréquence de permutation 0,339). [Contexte](resultats/46-insertion/summary.json) · [Copies sans message](resultats/47-copie/envelope.csv) · [Prédictions masquées](resultats/50-predire/metrics.csv)

## Ce qui ferait évoluer le verdict

1. Le [contrôle des ovales](lectures/RAPPORT.md) conserve deux lectures de f106r.45. Il reste à les faire évaluer par des spécialistes sur [la fiche de 34 fenêtres](lectures/ESSAI.md), en conservant les hésitations.
2. Les [229 interruptions appariées](images/TRAVERSEE_RESULTAT.md) et les [séries de coupures](images/MULTIPLES.md) laissent les jonctions occasionnelles indécises. Une nouvelle comparaison devrait d’abord démontrer qu’elle peut les détecter à faible fréquence.
3. Pour toute nouvelle clé, annoncer d’abord quelle limite elle relâche, comment reconnaître ses exceptions et quel passage elle doit lire sans réajustement. Une confirmation sémantique demanderait encore une expertise extérieure.

L’ordre des notes de protocole et celui des calculs sont propres à cette étude. Les chiffres 1 à 88 désignent des étapes locales, sans renumérotation des phases du projet. Travail exploratoire assisté par Codex. Photographies de la Beinecke Rare Book and Manuscript Library, Yale University, [MS 408](https://collections.library.yale.edu/catalog/2002046).
