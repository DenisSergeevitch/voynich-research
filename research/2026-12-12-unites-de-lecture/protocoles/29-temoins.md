# Vérification des deux formes sur le manuscrit

Note de contrôle **après** le résultat sur les quatre tables. J’ai regardé les treize emplacements placés par `src/exhibits.py` sur les huit faces, puis les lignes entières de f31r.8, f57r.3 et f66r.54. Les graphies attendues étaient visibles dans les légendes. Il s’agit d’un contrôle de position et de plausibilité, sans lecteur extérieur, sans arbitrage à l’aveugle. Les mots sont les lectures éditées en EVA, sans hypothèse sur leur sens.

| Locus | Rang sur la ligne | Lecture | Ce qu’on voit ou peut recouper |
|---|---|---|---|
| [f31r.8](https://collections.library.yale.edu/iiif/2/1006134/full/full/0/default.jpg) | 5 | `qokeody` | Hampe haute et petite courbe ouverte avant l’ovale. Une autre ligne passe au-dessus à droite. CD ligne 711 et FSG 1206 indiquent `4OFCO89` et `4ODCO8G`. |
| [f41v.4](https://collections.library.yale.edu/iiif/2/1006155/full/full/0/default.jpg) | 3 | `qokeody` | Initiale pâle, courbe et ovale au centre. GC `4ohco79`. |
| [f57r.3](https://collections.library.yale.edu/iiif/2/1006186/full/full/0/default.jpg) | 3 | `qokeody` | Deux formes sombres en fin de groupe, détail du raccord central moins sûr. CD ligne 1395 et FSG 2555 ont les deux suites de f31r.8 au troisième rang. FSG segmente ensuite différemment. |
| [f66r.54](https://collections.library.yale.edu/iiif/2/1006192/full/full/0/default.jpg) | 1, 2, 3, 6 | `qokeeody`, `qokeody`, `qokeody`, `qokeeody` | Les deux premiers tracés, surtout le premier, sont plus pâles. On peut comparer directement les petites courbes précédant l’ovale aux rangs 3 et 6. La limite entre 2 et 3 est plus serrée. Les huit groupes concordent chez ZL, IT et dans la conversion de FG. |
| [f66r.71](https://collections.library.yale.edu/iiif/2/1006192/full/full/0/default.jpg) | 8 | `qokeody` | Petite courbe près du bas de la hampe, ovale puis tracé foncé. GC `4ohco89`. |
| [f107r.44](https://collections.library.yale.edu/iiif/2/1006262/full/full/0/default.jpg) | 3 | `qokeeody` | Deux petites courbes et un ovale, petit intervalle devant la paire finale. FSG 5077 `4ODCCO8G`. |
| [f107v.16](https://collections.library.yale.edu/iiif/2/1006263/full/full/0/default.jpg) | 7 | `qokeody` | Une petite courbe, ovale près du dernier tracé. FSG 5109 `4ODCO8G`, décompte de groupes différent. |
| [f113r.10 et .50](https://collections.library.yale.edu/iiif/2/1006270/full/full/0/default.jpg) | 2, 8 | `qokeody`, `qokeeody` | Les deux largeurs se comparent sur cette face. En .10 la courbe touche l’ovale. FSG 5518 `4ODCO8G` en .10. |
| [f113v.19](https://collections.library.yale.edu/iiif/2/1006271/full/full/0/default.jpg) | 2 | `qokeeody` | Deux petites courbes visibles sous la ligne du dessus, seconde plus proche de l’ovale. |

Les 13 groupes sont répartis sur 10 lignes et seulement **cinq bifeuillets** (D2, F1, H1, T4, T5). Deux groupes d’un même bifeuillet ou deux conversions apparentées ne fournissent pas des confirmations indépendantes. Les deux formes sont attestées en apprentissage et en comparaison. La seconde partition a déjà été vue.

Les numéros de ligne des fichiers bruts désignent [CD](https://www.voynich.nu/hist/rand/voynich_orig.txt) et [FSG](https://www.voynich.nu/hist/reeds/FSG.txt). Voir `resultats/24-cas-decisifs/lines.json` pour les lignes d’origine retrouvées, `positions.csv` pour les 13 emplacements Yale, `register.json` pour les recalages. Une case vide signale l’absence d’alignement automatique de même cardinalité. Un `?` marque une lecture que le convertisseur n’a pas retenue. Les rectangles sont dérivés de repères existants et ne fixent pas les frontières du mot.
