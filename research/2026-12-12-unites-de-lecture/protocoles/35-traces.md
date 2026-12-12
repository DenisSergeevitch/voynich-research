# Contrôle sur images des 84 positions, après lecture de la transcription

Les étiquettes EVA étaient visibles pendant le contrôle. J’ai examiné les 83 vues localisées d’emblée puis la ligne restante f86v3.17. Les emplacements sont plausibles sur ces vues. Les images ne garantissent pas les frontières ou la lecture de chaque trait. Ce contrôle n’est pas une nouvelle transcription indépendante. Il n’attribue aucune valeur phonétique ou sémantique aux graphies.

| Groupe écrit en EVA | Positions | Même groupe converti au même rang dans CD | Idem FG | Repères visuels |
|---|---:|---:|---:|---|
| `qokchedy` | 18 | 1 | 11 | Fin renflée avant le dernier jambage. Le début de f81r.27 se mêle à un trait supérieur. En f115v.3 GC diverge, `4ok1c79` au lieu de la hampe habituelle `h`. |
| `qokchey` | 16 | 3 | 13 | Deux formes consécutives aux rangs 4 et 5 en [f115v.44](https://collections.library.yale.edu/iiif/2/1006275/full/full/0/default.jpg). L’écriture est moins nette en f107v.41. |
| `qokeol` | 6 | 1 | 4 | La dernière forme comporte une boucle prolongée. En f112v.21 GC porte `4ohcae`, ailleurs `4ohcoe`. |
| `okchey` | 10 | 3 | 8 | Le groupe se retrouve sans le trait initial descendant. En [f107v.38](https://collections.library.yale.edu/iiif/2/1006263/full/full/0/default.jpg), au rang 2, il précède la forme avec `q` au rang 3. L’ovale et la hampe ne sont pas tout à fait du même noir. GC ne tranche pas le premier de ces deux groupes au même rang. |
| `ykedy` | 12 | 5 | 9 | Un petit tracé initial à descente précède la hampe, parfois très proche en f34r.7. Espacement incertain en f40r.10, initiale divergente dans GC, encre pâle en f31r.13 et ligne dense en f86v6.44. |
| `okchedy` | 11 | 2 | 7 | L’initiale est ovale sans le long trait de `q`. En f115v.21, le trait venant de la ligne supérieure atteint le voisinage de la fin. |
| `kchedy` | 11 | 2 | 6 | Hampe au départ de la forme. Long trait courbe en f43r.6. Les intervalles internes des petits éléments varient, notamment en f85r1.5. |

La correspondance CD ou FG de la table est stricte sur le nombre de groupes et le rang. Une absence de confirmation peut provenir d’un autre découpage, d’une absence de relevé ou d’une lecture différente. Ces chiffres ne comptent pas des lectures humaines supplémentaires. L’apparat complet est dans `resultats/29-traces/lines.json` et les 84 positions sur 44 faces dans `resultats/30-depliant/positions.csv`.

**Correction signalée.** Au premier passage, le recalage géométrique était possible en [f86v3.17](https://collections.library.yale.edu/iiif/2/1006230/full/full/0/default.jpg), mais l’alignement séquentiel global avait omis le groupe d’indice 134 (base 0). Dans les 279 mots de la transcription et les 279 repères, `qokchey` n’apparaît qu’une seule fois dans chaque suite. L’indice 233 des repères est entouré de 47 groupes concordants à gauche et 45 à droite. La ligne visible est compatible avec `dsheody.qokchey.dal.or.odaiin.sar`. La correction locale conserve l’omission du premier passage dans son dossier et donne la position (3024, 1230)–(3224, 1333). Le même principe de rapprochement ne doit pas servir d’évaluation à l’aveugle d’un mot inconnu.

**Sources.** `FREQUENT.json` ajoute 17 faces dont deux partagent le même JPEG. Le scan 1006243 inadéquat à f95v2 sert maintenant pour f95v1. Les références et repères proviennent de [Voynichese](https://www.voynichese.com/) et de l’[instantané des boîtes](https://github.com/lrozanova/voynich-units/tree/66f8adaadc120f93e8a4c906685ba66a9d3ab847/morphometry_voynichese/voynichese_boxes). Les originaux photographiques sont exclusivement ceux de la bibliothèque de Yale.
