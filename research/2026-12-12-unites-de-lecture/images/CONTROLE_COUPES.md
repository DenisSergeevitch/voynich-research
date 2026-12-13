# Contrôle des zones de texte

Les 93 panneaux de [l’index](panneaux.json) ont tous été recalés, y compris les dépliants. Les 276 fichiers de cette partie ont été lus et vérifiés par SHA-256. Le nombre de points d’appui retenus est d’au moins 285 par panneau et le 95e centile d'erreur par panneau atteint au maximum 5,908 pixels. Ce nombre concerne la transformation entre photos. Les rectangles des mots peuvent être faux même quand la transformation est bonne.

## Contrôle des planches remises

Les 26 zones ont été revues à l’image après rectification de la planche 4. Elles contiennent les formes visées. Une forme très pâle telle que f73v.1 reste très difficile à lire. La présence du groupe de signes à cet endroit ne vaut pas arbitrage de son orthographe. Les [repères](geometrie/planches.csv) comparent les territoires de mots du visualiseur avec les rectangles des planches sur la photo native. La colonne IT est celle de Takahashi, dont la lecture f99r.1 diffère de ZL. Deux groupes, f68r1.26 et f73v.23, sont retrouvés par une case unique de même graphie dans la zone, hors de l’alignement séquentiel. Le bloc de f82v.44 ne mesure que deux mots.

Deux erreurs de localisation du visualiseur sont particulièrement nettes. Pour `opcheor` sur f89r2.5, le début du rectangle de la carte tombe sur la plante, 144 pixels avant le début du soulignement manuel. Pour `doldam` à f99v.31, le rectangle x = 2 349–2 439 couvre presque exclusivement un dessin, tandis que le groupe visé est visible plus à droite, vers x = 2 496–2 658. Sur cette planche, la région conservée va de x = 2 223 à 2 685 et contient le mot complet. Les 26 lectures et les repères originaux sont [détaillés ici](regions.json).

## Premier passage des interruptions

Le protocole [INTERRUPTIONS](INTERRUPTIONS.md) est antérieur à la cotation. On exige une distance horizontale libre d’au moins 58 pixels et un décalage vertical maximal de 82 pixels entre centres des boîtes. Ces deux choix ont été écrits dans le script avant d’examiner les cartes. Parmi les 383 interruptions, trois n’ont pas de côté sûr, 30 sont trop étroites, une est trop décalée. Il reste 349 passages sur 79 panneaux, dont 290 avec les deux côtés sûrs. Hauteur des traits orange calculée en chaque bord, centrée sur le groupe de signes.

[Cotation sur cartes](coupes1.csv) sans identifiants de page ni transcription. Il y a 121 axes étroits, 100 organes floraux, fructifères ou autres, 24 limbes, 5 pieds, 28 mixtes, 70 incertains et une région vide. Parmi ces 349 cartes, les neuf où du texte potentiellement lisible était apparent à côté ou près du bord sont marquées. Les cinq cas de pieds ne représentent que deux faces (f39v et f87v). L’une de leurs cartes porte une fuite de texte. On sait déjà, à la lecture d’un [ancien contrôle de segmentation](../../2026-11-18-dam-en-fin-de-ligne/lecture-continue/RAPPORT.md), que f54r.7 comporte `dam dam` dans un tronçon après une coupure. Ce folio ne pourra apporter une preuve nouvelle pour cette suite.

## Deuxième passage à faire avant lecture des mots

Revoir les 79 panneaux dans leur ensemble avec les cases masquées, un ordre différent, sans numéro de folio ni indication des premières réponses. Attribuer les mêmes codes en tenant compte de la direction des branches, de la position par rapport au départ des feuilles et du contexte. Distinguer la base du dessin et une simple tige qui en émerge. Un doute reste X si l’on ne peut décider. Coder toute fuite lisible concernant le lieu observé. Résultat principal conservateur limité aux accords. Les corrections au vu du contexte forment une description élargie distincte. Un même lecteur et des photographies déjà connues limitent l’indépendance de la relecture.
