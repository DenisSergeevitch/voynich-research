# Deux fois le même groupe à f106r.45 ?

**Conclusion du 13 décembre.** Je conserve `okain [a:o]kain` dans l’appareil de variantes. Le premier groupe commence par une boucle fermée. Le second a un flanc oblique plus saillant. Lire `akain` au second endroit explique plusieurs relevés, mais le critère de forme annoncé avant les deux relectures ne permet pas de trancher. Les deux graphies restent possibles. Il s’agit d’une question de transcription. Le sens des signes reste inconnu.

> Pour participer au contrôle, commencer par [les 34 fenêtres sans réponses](ESSAI.md). Les résultats et les légendes ci-dessous dévoilent des identifiants.

[![Comparaison des deux groupes, au centre de la ligne 45](https://collections.library.yale.edu/iiif/2/1006260/526,3010,735,205/full/0/default.jpg)](https://collections.library.yale.edu/iiif/2/1006260/526,3010,735,205/full/0/default.jpg)

Sur [le feuillet original, Yale, MS 408, image 1006260](https://collections.library.yale.edu/catalog/2002046?child_oid=1006260), la paire se trouve après la fin de `ysheedal`, avant `otar`. Comparer avec le groupe qui suit `ar`, [douze lignes plus haut](https://collections.library.yale.edu/iiif/2/1006260/1465,2285,590,160/full/0/default.jpg). Le petit trait de droite se distingue même lorsque la boucle semble fermée.

| [Premier groupe](https://collections.library.yale.edu/iiif/2/1006260/667,3096,82,76/full/0/default.jpg) | [Second groupe](https://collections.library.yale.edu/iiif/2/1006260/855,3092,82,76/full/0/default.jpg) | [Point de comparaison du même feuillet](https://collections.library.yale.edu/iiif/2/1006260/1579,2340,82,76/full/0/default.jpg) | [Autre désaccord à f79v](https://collections.library.yale.edu/iiif/2/1006217/1264,1957,82,76/full/0/default.jpg) |
|:---:|:---:|:---:|:---:|
| <img src="https://collections.library.yale.edu/iiif/2/1006260/667,3096,82,76/full/0/default.jpg" width="164" alt="Premier ovale de la paire"> | <img src="https://collections.library.yale.edu/iiif/2/1006260/855,3092,82,76/full/0/default.jpg" width="164" alt="Second ovale de la paire"> | <img src="https://collections.library.yale.edu/iiif/2/1006260/1579,2340,82,76/full/0/default.jpg" width="164" alt="Début du groupe 7 de la ligne 33"> | <img src="https://collections.library.yale.edu/iiif/2/1006217/1264,1957,82,76/full/0/default.jpg" width="164" alt="Groupe 3 de f79v.27"> |
| `okain` | `okain` ou `akain` | `akair` suivi de `aiir` | `akain` ou `okain` |

## Ce que disent les sources

| Source | f106r.45 | Limite |
|---|---|---|
| [ZL 3b](https://www.voynich.nu/data/ZL3b-n.txt) ligne 7200 et [IT 2a](https://www.voynich.nu/data/IT2a-n.txt) ligne 4653 | `okain.okain` | Le groupe précédent a un espace faible dans ZL. |
| [J. H. Tiltman, 1951](https://www.voynich.net/reeds/docs/tiltman.txt), p. 218, `25D`, ligne 112 | `ODAIL ODAIL` | [L’interlinéaire LSI](https://voynich.nu/data/beta/LSI_ivtff_0d.txt), ligne 35015, rend les deux par `okain`. C’est le même avis. |
| [FG et ses espacements](../protocoles/69-deux-initiales.md) | `ODAN,ODAN` | Comparaison locale. Plus loin les rangs divergent. |
| [GC 2a](https://www.voynich.nu/data/GC2a-n.txt) | `ohan.ahan` | Son alphabet n’est pas l’EVA. L’opposition initiale est visible dans les codes. |
| [Carte des glyphes de Ryan Allen](../references/allen-2026-11-22/README.md) | `okain`, `akain` | Le premier cadre automatique commence 95 pixels trop tôt par rapport au registre. Le second porte la marque d’un arbitrage humain. |
| [Mesure locale](../resultats/69-stabilite/calls.csv), cases .w2 et .w3 | `o` puis `a`, sur 17 réglages chacun | Les réglages partagent les mêmes pixels. [Le déplacement du premier cadre](../resultats/70-origines/calls.csv) change sa réponse. |
| [AI-MUSE, E42 S.r.l.](https://ai-muse.eu/voynich/), [fichier de lignes](https://ai-muse.eu/data/voynich/ai-muse-voynich-lines.jsonl), ligne 4204 | `okain akain` | `fold5` a été entraîné sur ZL hors de cette page. Le modèle omet le `y` initial. L’alignement par contexte garde la paire. Caractère illisible signalé ailleurs dans la ligne. |

À f106r.33, ZL écrit `akair,aiir` et IT `akair.aiir`. Le premier groupe commence par `a` dans les deux éditions. GC donne `ahaz.aZ`, Tiltman `ADAIR AIIR` à la ligne 96 et AI-MUSE garde l’initiale à la ligne 4191. Le choix de l’espace reste ouvert. Les différentes conversions d’un même témoignage ne comptent pas pour des avis indépendants.

## Le lecteur de ligne reproduit-il les ovales ailleurs ?

Le [plan de comparaison](PLAN.md) fixe les critères avant le calcul d’ensemble. Le cas de départ et plusieurs sorties d’AI-MUSE étaient déjà connus. Les contrôles sont des positions où les éditions s’accordent. Elles-mêmes peuvent se tromper.

- Sur **1 820 positions**, 1 486 ont une ligne de paragraphe appariée par position, transcrite par un modèle ayant omis la page et respectant les filtres. Parmi celles-ci, 192 diffèrent dans le reste du mot ou sortent de la paire visée, 85 ont plusieurs alignements et 5 sont supprimées. Il reste **1 204** initiales comparables. [Détail des refus](mesures/audit.json)
- AI-MUSE conserve **190 des 192** `a` et **1 010 des 1 012** `o` dans ce sous-ensemble. La sélection exigeant que le reste du mot soit identique favorise les bonnes lectures. Ce n’est pas un taux de précision général de l’OCR. L’entraînement s’appuie sur l’une des éditions de contrôle.
- Les deux méthodes rendent ensemble 1 132 avis, dont 1 064 identiques. Toutes deux diffèrent de la référence au même endroit une seule fois, à [f116r.37](https://collections.library.yale.edu/iiif/2/1006276/640,2320,354,161/full/0/default.jpg), `oiin` lu avec une initiale `a`. Ce désaccord commun disparaît si on demande les deux voisins ou la stabilité sur les 17 réglages. Sur les **295** cas où le contour est stable et l’OCR comparable, on compte cinq divergences entre machines. Aucun changement commun. Le contrôle à deux origines de cadre conserve 255 cas et aucun changement commun. [Tableau complet](mesures/controls.csv)
- Sur 485 `o` avant `k`, 348 sont lisibles sous ces conditions. Tous restent `o`. Cela comprend **41 des 55** `okain`. Aucun `a` avant `k` ne faisait partie de ces 1 820 témoins. Parmi les [13 débuts `ak` trouvés en séparant les espaces faibles de ZL](mesures/rare.csv), 8 sont comparables et **3 changent en `ok`**. Le `a,kain` de [f104v.39](https://collections.library.yale.edu/iiif/2/1006257/778,2600,317,166/full/0/default.jpg) reste à part. Le lecteur de ligne ne conserve pas le petit groupe isolé.
- Dans la [série de 89 doublons](mesures/doubles.csv), 26 ont une initiale et une longueur admissibles et 14 permettent une comparaison des deux initiales. Seul f106r.45 change. C’est le cas qui a lancé l’expérience.

## Deux relectures masquées

Le [protocole](LECTEURS.md) fixe un critère graphique avant les réponses. Deux agents IA distincts ont reçu chacun les 34 petites images dans un ordre différent, sans folio ni proposition de transcription. Ils n’ont pas reçu les avis des autres. Un même modèle peut produire les mêmes biais. L’analyste qui a préparé les fenêtres avait vu les résultats. Ni le nouvel exercice ni les relectures du même scan ne valent validation externe.

Chaque agent a obtenu **20 accords et deux abstentions sur les 22 témoins** pour le débordement à droite. Le premier obtient 8 sur 8 devant les suites appariées de `a` et 7 sur 8 pour `o`, le second 7 et 8. Les deux obtiennent 5 sur 6 sur f106r. Ils atteignent le seuil annoncé. Sur les douze cas particuliers, dix orientations de forme concordent et deux restent en suspens. [Mesures](avis/calibration.csv) · [Désaccords](avis/decisions.csv) · [Réponses B](cartes/lecture-B.csv) · [Réponses D](cartes/lecture-D.csv)

| Cas | Lecture libre des deux agents | Trait débordant, B puis D | Ce qu’on en retient |
|---|---|---|---|
| f106r.45, premier | `o` et `o` | Non, non | Accord avec les éditions. |
| f106r.45, second | `a` et `a` | Oui, incertain | **Abstention sur le critère fixé.** Une préférence libre ne remplace pas le détail demandé. |
| f106r.33 après `ar` | `a` et `a` | Oui, oui | Point de comparaison sur la même page. |
| [f79v.27](https://collections.library.yale.edu/iiif/2/1006217/1194,1900,372,175/full/0/default.jpg), groupe 3 | `o` et `o` | Non, non | ZL lit `akain`. IT et l’OCR lisent `okain`. GC a `ohan`. Le contour automatique est instable. |
| [f108v.12](https://collections.library.yale.edu/iiif/2/1006265/981,896,82,76/full/0/default.jpg), groupe 3 | `a` et `a` | Oui, oui | Ici l’OCR donne `o` face au `a` des éditions. |
| [f115v.43](https://collections.library.yale.edu/iiif/2/1006275/2287,2921,82,76/full/0/default.jpg), fin de ligne | Doute et doute | Incertain, incertain | Le conflit `aky` ou `oky` persiste. |
| [f116r.37](https://collections.library.yale.edu/iiif/2/1006276/726,2363,82,76/full/0/default.jpg), groupe 3 | `o` et `o` | Non, non | Le désaccord commun de l’OCR et de notre contour central peut être trompeur. |

## Conséquence pour la recherche

Dans le [registre utilisé à l’étape 69](../resultats/69-stabilite/impact.json), si l’on remplace uniquement le second `okain` de f106r.45 par `akain`, les doublons passent de 89 à 88. Le groupe `okain` passe de 77 à 76 occurrences, toujours sur quinze bifeuillets. Le groupe `akain` apparaît une fois dans cette sélection. Une clé fondée sur la répétition parfaite à cet endroit doit annoncer ce qui arrive dans les deux versions. Aucune édition n’a été corrigée en silence.

Ce qui aiderait le plus serait une lecture du trait par des spécialistes ayant noté leurs critères avant de consulter les transcriptions, ou un autre cliché permettant de distinguer la fin du trait de l’encre voisine. [Méthode et fichiers pour la reproduction](METHODS.md).
