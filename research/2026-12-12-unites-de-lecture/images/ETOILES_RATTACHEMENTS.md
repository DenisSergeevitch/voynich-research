# À quelle étoile rattacher l’inscription ?

**Contrôle ajouté après observation de f68r2.** La [carte initiale](ETOILES_RESULTAT.md) donne **263,5 sur 288**, le maximum obtenu. La relation entre taille et présence d’une inscription résiste à cinq changements de rattachement dans la liste déclarée. Elle peut s’inverser au sixième. Cette comparaison ne dit rien du sens des mots.

## Refaire les choix

Chaque inscription garde son étoile ou prend un concurrent `near-Sxx` des [liens consignés](etoiles-liens.csv). On garde les 36 centres à moins de 850 pixels de (3510, 1763), donc on écarte S48. Les deux mots de .25 restent ensemble. Aucune étoile ne reçoit deux inscriptions. Sur les 1 152 combinaisons, **144** satisfont cette contrainte. Quatre positions ont chacune deux choix indépendants (.10, .14, .19, .20). Les couples .15/.16 et .25/.28 en ont chacun trois, soit 16 × 3 × 3.

Chaque étoile retenue est comparée aux douze sans inscription. La taille vaut la demi-somme de la hauteur et de la largeur. On compte un point si l’étoile retenue est plus grande, la moitié en cas d’égalité.

| Règle appliquée aux liens déclarés | Affectations | Points sur 288 |
|---|---:|---:|
| Tous les choix compatibles | 144 | 136,5 à 263,5 |
| Exactement un changement | 6 | 230 à 250,5 |
| Même côté du milieu horizontal de la case | 8 | 206,5 à 263,5 |
| Même côté, strictement hors de la largeur de la case | 1 | 263,5 |
| Centre à 25 pixels au plus de la bande verticale du texte | 4 | 227 à 263,5 |

Deux affectations descendent sous 144 points. Le minimum remplace .10 par S17, .14 par S77, .16 par S45, .19 par S69, .20 par S21 et .25 par S15. L’autre déplace aussi .28 vers S49. Les sept centres cerclés gardent entre quatre et sept inscriptions. **Les choix n’ont pas de poids connus.** Ces décomptes ne donnent aucune probabilité.

## Que signifie « plus proche » ?

Sur le [cliché de Yale](https://collections.library.yale.edu/catalog/2002046?child_oid=1006196), [olcheesey](https://collections.library.yale.edu/iiif/2/1006196/3540,964,860,630/full/0/default.jpg) commence contre une pointe de S18. Le rectangle est pourtant plus proche du centre de S77. La fin de [chodar](https://collections.library.yale.edu/iiif/2/1006196/3640,1670,780,650/full/0/default.jpg) approche S55, suivie elle-même de `shchy`. Choisir séparément le plus proche attribuerait deux fois S55 et S79.

En minimisant la somme des distances sur les 144 affectations, on obtient **185** points du centre de l’étoile à la case, **249** au milieu du bord vertical le plus proche et **142** au centre de la case. Retrancher à la première distance le rayon d’affichage donne **241,5**. Ce rayon dépend du classement initial. Refaire la sélection des concurrents avec la même marge de 25 pixels sans retrancher ce rayon donne 864 affectations, de 98,5 à 263,5.

## Contrôle sans partir des liens de f68r2

Sur f68r1, 28 centres sur 29 sont à gauche du texte et un à droite. Le plus éloigné est à 93 pixels de la case. On essaie les deux côtés, hors de la largeur de la case, avec au plus 25 pixels de débordement vertical et 118 de distance totale (93 + 25). Cette convention exploratoire retrouve une seule affectation sur f68r1 et **huit sur f68r2, de 196 à 263,5**. Les mêmes bornes tiennent à 110 et 150 pixels. Toutes les étoiles de f68r1 portent une inscription. Ce panneau ne réplique donc pas la comparaison de tailles.

Le 95ᵉ centile des résidus du recalage de f68r2 vaut 4,21 pixels. Déplacer toutes les cases de −5, 0 ou +5 pixels sur chaque axe conserve les bornes du contrôle latéral. Recalculer les réserves d’origine sur ces neuf grilles donne de 8 à 1 620 affectations, jusqu’à 130,5 points au minimum. Ces déplacements ne bornent ni les erreurs de délimitation des lettres ni celles des [tailles dessinées](ETOILES_TAILLE.md).

[Choix et vues Yale](rattachements/candidats.csv) · [144 affectations](rattachements/affectations.csv) · [Variantes](rattachements/scenarios.csv) · [Décalages](rattachements/decalages.csv) · [Empreintes](rattachements/provenance.json)

Depuis ce dossier, lancer `python3 star_links.py --out /tmp/audit-etoiles` avec un chemin neuf. L’option `--scans DOSSIER` vérifie en plus les cinq fichiers locaux du [registre](SOURCES.json) et les 54 cases projetées par les [matrices conservées](etoiles-geometrie.json). Le [programme](star_links.py) vérifie le dénombrement par deux méthodes et les points par somme des rangs.
