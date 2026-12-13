# Un dessin peut-il interrompre un mot ?

**Deux rapprochements sur 229 coupures comparables.** Il y en aurait 2,79 en moyenne sous redistribution des coupures et des espaces ordinaires dans les groupes appariés. Les observations ne permettent pas d’appliquer une consigne générale de soudure des mots. Une coupure occasionnelle reste possible.

| À gauche et à droite du dessin | Un seul groupe ailleurs | Ce qui gêne la lecture |
|---|---|---|
| [f87v.15](https://collections.library.yale.edu/iiif/2/1043429/1810,2625,835,278/full/0/default.jpg), `or` et `al`, de part et d’autre d’un gros pied brun, ligne du bas | `oral` en fin de ligne sur [f82v.33](https://collections.library.yale.edu/iiif/2/1006223/2272,2180,430,220/full/0/default.jpg) et [f105r.16](https://collections.library.yale.edu/iiif/2/1006258/1330,1420,402,219/full/0/default.jpg) | Les deux fins de ligne diffèrent de la position de cette coupure intérieure. Autre occurrence à l’intérieur de f96v.10, dans l’herbier, exclu du lexique de référence. |
| [f2r.3](https://collections.library.yale.edu/iiif/2/1006078/1005,561,682,237/full/0/default.jpg), `y` et `chor`, au milieu de la fenêtre | `ychor` en tête de [f106r.9](https://collections.library.yale.edu/iiif/2/1006260/245,655,540,218/full/0/default.jpg) et de f86v5.20 | Les huit `ychor` sûrs de la prose sont en tête de ligne. La jonction proposée arriverait en troisième position. |

Parmi 1 048 lignes de l’herbier, 383 frontières correspondent à des interruptions. Après retrait de cinq coupures incertaines et de 67 lectures insuffisantes, on en conserve 311. Parmi elles, 229 ont des espaces témoins de mêmes longueurs à gauche et à droite, même position par rapport au début et à la fin de ligne, même bifeuillet, même main et même classe de Currier. Le lexique exige une attestation sur au moins deux bifeuillets extérieurs à l’herbier. Réunir les deux groupes autour de 592 espaces de comparaison donne aussi cinq succès, dont `or.aiin` deux fois, `od.ar`, `ar.aiin` et `ol.chedy`. L’attente de 2,79 utilise les effectifs de chaque strate, pas la proportion globale de ces cinq cas.

Cinq bifeuillets sur 29 modifient le contraste, sous le seuil requis de huit. La fréquence de 25 sur 32 par inversion des signes est purement descriptive. En limitant les témoins aux mêmes faces, on garde 1 cas sur 129 pour 1,17 attendu. [L’étalonnage](LIMITE_JONCTION.md) n’identifie que 16 séries sur 500 lorsque dix pour cent des coupures reçoivent un vrai mot séparé. Une absence de résultat sur ce test peu sensible ne démontre pas l’absence de mots coupés.

[Plan antérieur au décompte](TRAVERSEE.md) · [Inventaire](controle-jonction/inventory.json) · [Frontières et témoins](jonctions/locations.csv) · [Sensibilités](jonctions/estimate.csv) · [Positions](jonctions/tokens.csv) · [Calcul](across.py)

## Trois exemples choisis après le test

En EVA, `<->` indique une interruption par une illustration. À la lecture d’un fac-similé, voir en alternance un signe et une tige permet de reconnaître la coupure. On ne voit pas la valeur linguistique d’un espace que le dessin a absorbé.

| Face et ligne | Groupes lisibles | Comparaison |
|---|---|---|
| [f22v.10](https://collections.library.yale.edu/iiif/2/1006117/901,1155,1110,371/full/0/default.jpg) | `s<->or.ytal`, séparés par une large feuille verte | Sur [la première ligne](https://collections.library.yale.edu/iiif/2/1006117/2000,392,522,225/full/0/default.jpg) de la même face, `sor` est écrit ensemble à droite du dessin. GC et FG accolent la suite de la ligne 10 à `or`. Seul le choix ZL, IT ou CD permet d’arrêter la comparaison juste après `or`. |
| [f36r.5](https://collections.library.yale.edu/iiif/2/1006144/880,816,751,276/full/0/default.jpg) | `s<->o<->r<->chy`, entre des détails bleus et les tiges | Le découpage de CD, `2SOR<->S9`, ne s’aligne pas simplement sur FG, `2.O.R.TG`. La quatrième unité pourrait être aussi concernée. |
| [f26r.8](https://collections.library.yale.edu/iiif/2/1006124/1000,872,797,265/full/0/default.jpg) | `s<->ok<->ol` et une autre interruption | Le groupe `sokol` se trouve sur [f78r.11](https://collections.library.yale.edu/iiif/2/1006214/1287,848,602,211/full/0/default.jpg), avant `or`. Les deux séquences se correspondent aussi en GC (`s.oh.oe` et `sohoe`), CD (`2<->OFOE` et `2OFOE`) et FG (`2.OD.OE` et `2ODOE`). |

Le premier exemple n’a pas de strate appariée. Les deux autres rassemblent trois groupes et sortent du test des paires. Le signe `s` se trouve seul dans 14 des 342 groupes sûrs juste avant une interruption, contre 25 sur 2 013 à l’intérieur des portions de prose. Le choix des exemples exploite ce fait et l’éventail de jonctions possibles. Il faudra également comparer les solutions qui commencent ou finissent un groupe au bord d’un dessin. Aucune de ces inscriptions ne nomme à coup sûr l’élément illustré.

[Passages non normalisés dans cinq transcriptions](temoins/passages.csv) · [Toutes les occurrences de ces quatre graphies dans la prose concordante](temoins/occurrences.csv) · [Extraction](witnesses.py). Une case vide correspond à un identifiant non trouvé dans ce fichier. Les transcripteurs ont consulté le même manuscrit. Les coordonnées automatiques n’ont pas servi à trancher une lecture. Pour f82v.33, la boîte automatique s’arrête trop à gauche et le lien inclut la fin de ligne jusqu’après la dernière lettre.

Photographies de la Beinecke Rare Book and Manuscript Library, Yale University, [MS 408](https://collections.library.yale.edu/catalog/2002046). Les liens ouvrent directement les fenêtres vérifiées sur les scans.
