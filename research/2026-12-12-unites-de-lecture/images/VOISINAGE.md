# Que partagent les deux dessins près de `okchdy` ?

**Dans ces deux fenêtres, on voit une ouverture de conduit. Une seule montre un personnage.** C’est une association locale, assez fréquente pour qu’une coïncidence reste possible. Nous n’avons aucun troisième exemple dans ces 60 légendes pour éprouver une lecture de `okchdy`.

| [f78r.2](https://collections.library.yale.edu/iiif/2/1006214/1430,125,680,570/full/0/default.jpg) | [f83v.34](https://collections.library.yale.edu/iiif/2/1006225/1820,1780,827,743/full/0/default.jpg) |
|:---:|:---:|
| ![Deux bords autour d’une ouverture](https://collections.library.yale.edu/iiif/2/1006214/1430,125,680,570/full/0/default.jpg) | ![Personnage près d’une ouverture](https://collections.library.yale.edu/iiif/2/1006225/1820,1780,827,743/full/0/default.jpg) |
| Conduit et ouverture. Aucun corps visible dans le rayon fixé. | Conduit et ouverture. Personnage partiellement entouré par un bassin. |

À [f78r.1 sur la même page](https://collections.library.yale.edu/iiif/2/1006214/160,100,2340,945/full/0/default.jpg), la légende `okchdldlo` accompagne elle aussi un conduit ouvert. Cette ressemblance a motivé la comparaison. Les deux exemples de départ, [déjà connus](../../2026-11-18-gestes-des-bains/gestes/paire/RAPPORT.md), sont de la même main selon les métadonnées. ZL et IT concordent sur la forme retenue. Leur accord ne résout pas les variantes des autres transcriptions.

## Ce qui a été observé sans proposer de mot

Le [plan](VOISINAGE_PLAN.md) fixe le rayon à 300 pixels du milieu de la légende. Deux agents IA ont reçu les gros plans en deux ordres distincts, sans indication du folio, avec le centre signalé et les mots recouverts. L’auteur de la sélection connaissait les images. Un personnage et un conduit peuvent coexister. Les incertitudes sont conservées. Les deux agents peuvent partager les mêmes biais.

| Motif | Présent pour les deux | Absent pour les deux | En suspens |
|---|---:|---:|---:|
| H · Visage ou corps | 47 | 12 | 1 |
| C · Conduit | 25 | 21 | 14 |
| J · Ouverture intérieure visible | 22 | 36 | 2 |
| B · Bassin entourant une personne | 31 | 22 | 7 |

Aucune opposition franche entre « présent » et « absent ». Les deux agents ont signalé **16 fenêtres avec des restes d’écriture**, dont les deux `okchdy`. Aucun n’a signalé reconnaître une page. Le masquage est imparfait. Retirer tous les cas signalés supprime la paire à l’origine de la question. Les 22 ouvertures ne représentent pas forcément 22 objets différents, car deux fenêtres peuvent se recouper.

Un seul autre groupe se répète sur plusieurs bifeuillets, `otedy`. Ses quatre emplois donnent quatre comparaisons entre bifeuillets. Deux partagent un personnage, deux ne partagent aucun motif positif certain. Trois fenêtres montrent un personnage et la dernière reste indécise sur ce point. Un corps est déjà visible dans 47 fenêtres sur 60.

[Votes A](voisinage/lecteur-A.csv) · [Votes B](voisinage/lecteur-B.csv) · [Correspondances](voisinage/key.csv) · [Détails](voisinage/mesures/features.csv) · [Accord](voisinage/mesures/agreement.csv) · [Répétitions](voisinage/mesures/repeats.csv)

## La graphie prédit-elle les motifs sur un autre bifeuillet ?

On retire à tour de rôle un bifeuillet. Les [ressemblances graphiques](COMPARAISON.md) avec les autres bifeuillets classent les légendes sur le support retiré. On compare les inscriptions de longueur égale d’un même panneau où les deux situations sont visibles. On pondère les panneaux puis les bifeuillets également. Les réaffectations préservent panneau, catégorie éditoriale et longueur. Les paires peuvent partager des légendes.

| Motif | Paires bien classées, brut | Bifeuillets évaluables | Score pondéré | Réaffectations distinctes |
|---|---:|---:|---:|---:|
| H | 1 / 17 | 3 | 0,019 | 24 |
| C | Aucune paire | 0 | Indéfini | 0 |
| J | 5 / 9 | 2 | 0,750 | 2 |
| B | 8 / 19 | 4 | 0,500 | 192 |

Il faut au moins trois supports évaluables, dix paires et assez de réaffectations pour atteindre le seuil de 0,0125. Seul B satisfait ces conditions. **35 des 192** affectations donnent un résultat au moins aussi haut, soit 0,182. En retirant M2, le score tombe à 0,150. En retirant les deux exemples de départ il vaut 0,225. Pour J, le score de 0,750 tombe à 0,188 sans M4 et à 0,500 sans les fenêtres à écriture résiduelle. Le score bas de H ne valide pas une lecture inversée choisie après mesure.

Sur 16 cas artificiels équilibrés, le [contrôle positif](voisinage/mesures/control.json) retrouve le classement parfait installé. Deux des 256 affectations l’égalent. Avec des légendes identiques, chaque score vaut 0,5. Ce contrôle vérifie le classement. Le faible nombre de dispositions réelles empêche de conclure pour trois motifs.

[Scores et retraits](voisinage/mesures/scores.csv) · [Paires](voisinage/mesures/pairs.csv) · [Fabrication des fenêtres](neighbour_cards.py) · [Calcul](neighbours.py)

Depuis le dossier de l’étude, avec les [sources configurées](../REPRODUCTION.md), employer des dossiers neufs hors dépôt. La seconde commande réutilise les votes archivés. Les images, le tableau de correspondance et les notes doivent être séparés pour toute nouvelle lecture.

```sh
tmp=$(mktemp -d)
python3 -B images/neighbour_cards.py --out "$tmp/windows"
python3 -B images/neighbours.py --out "$tmp/scores"
diff -rq images/voisinage/mesures "$tmp/scores"
```
