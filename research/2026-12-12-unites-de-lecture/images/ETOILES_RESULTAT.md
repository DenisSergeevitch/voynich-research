# Des étoiles, des inscriptions, trois questions

Dans le [dépliant de Yale](https://collections.library.yale.edu/catalog/2002046?child_oid=1006196), le panneau de gauche se repère par le soleil du haut et le deuxième par son croissant. Je compte 29 étoiles et 29 légendes sur le premier. Sur le second, 59 étoiles, dont 24 avec une inscription et 35 sans légende individuelle. Les 53 inscriptions sont celles du [catalogue de René Zandbergen](https://www.voynich.nu/q09/index.html#f68r1). Mes identifiants locaux S01 à S88 renvoient aux [centres et transcriptions](etoiles/drawings.csv) et ne sont pas ceux de Stephen Bax.

## Le même mot revient-il ?

Dans Takahashi (IT2a), les 52 légendes d’un seul mot présentent **52 graphies différentes**. En ZL3b, on en retient 51 et toutes sont différentes. Les deux éditions s’accordent sur un mot simple dans 39 cas (23 et 16). On ne peut pas additionner les éditions. Elles décrivent le même parchemin. Le groupe `odair chol` à f68r2.25 est un seul emplacement et deux mots.

Une étiquette singulière n’a pas besoin d’être un nom propre. Les dessins pourraient aussi porter des qualificatifs, des numéros ou des repères de liste. Il n’y a pas de traduction dans les transcriptions. À f68r1.26 on trouve `otor` puis on reconnaît ce même groupe au-dessus dans la première ligne du panneau, au rang 7 chez IT et ZL. La variante historique `otar` dans la ligne est à conserver. `otor` figure aussi au contact d’un tracé végétal dans `otor<->chy` (f99v.3). Le [contrôle en marge](../../2026-11-18-etoile-en-images/RAPPORT.md) retrouve dans le cahier final huit lignes avec ce mot, quatre avec étoile à cette hauteur et quatre sans. Les quatre étoiles coïncident avec les quatre débuts de paragraphe.

## Peut-on dessiner l’étoile en lisant la légende ?

Deux relevés du même opérateur avec changement d’ordre et d’orientation donnent 13 différences de cotation de pointes, y compris les différences de doute. S63 est la seule qui bascule entre les deux classes prévues. Aucune différence de jugement sur le contour central. L’accord d’un même opérateur ne valide pas son interprétation. Les 13 associations moins sûres ont été signalées d’après la position du texte ou la présence de voisins. Leurs identifiants n’ont pas été choisis pour améliorer le résultat.

| Test avec légendes simples concordantes et attaches nettes | Panneau 1 | Panneau 2 | Moyenne | Fréquence parmi les redistributions |
|---|---:|---:|---:|---:|
| Prédire un centre cerclé par ressemblance avec les inscriptions de l’autre panneau | 57,1 % | 50,0 % | 53,6 % | 0,4393 puis 0,4214 à longueur comparable |
| Prédire au moins huit pointes | 4 contre 16 | 0 contre 8 | suspendu | manque de comparaisons |
| Plus longue inscription près de la plus grande des deux étoiles | 44,9 % | 41,1 % | 43,0 % | 0,8090 |
| Prédire la plus grande par les ressemblances de graphies apprises sur l’autre panneau | 52,4 % | 42,9 % | 47,6 % | 0,5866 puis 0,6544 à longueur comparable |

Le score sur le contour inclut 28 observations (7 contre 14 et 2 contre 5). Avec les attaches incertaines, 38 observations et un score de 43,9 %. Les mots de 29 dessins (21 et 8) contribuent aux épreuves de taille. Les paires sont corrélées et chaque panneau reçoit le même poids. Tous les dessins viennent d’une seule face et de la même main attribuée. Un résultat près de 50 % avec aussi peu d’observations ne signifie pas que les étiquettes sont vides de sens. Aucun de ces contrôles ne confirme les interprétations simples mises à l’épreuve. La méthode ne détermine pas l’identité d’un astre dans le ciel.

[Plan du premier test](ETOILES.md) · [Attaches et réserves](ETOILES_GEOMETRIE.md) · [Essais par lecture](etoiles/tests.csv) · [Essai séparé sur les tailles](ETOILES_FORME.md) · [Résultats complets](etoiles-mots/scores.csv)

## Quand une étoile reçoit-elle une inscription ?

**Observation faite après le premier test.** Sur f68r2, les sept centres à contour distinct ont une inscription voisine. Aucune étoile de la couronne extérieure n’en porte. Dans le schéma de repérage employé ici, 23 centres sont à plus de 850 pixels du milieu approximatif. Un vingt-quatrième (S12) est à la limite de la couronne. La comparaison peut être refaite sans ce point. Nous avons remesuré chaque dessin à la même échelle, indépendamment de son rayon d’affichage, sur une grille de dix pixels.

| Ensemble f68r2 | Avec inscription | Sans | Taille médiane, pixels Yale | Paires gagnées avec demi-point pour les égalités |
|---|---:|---:|---:|---:|
| Tous | 24 | 35 | 127,5 contre 92,5 | 805,5 sur 840, soit 95,9 % |
| Intérieur | 24 | 12 | 127,5 contre 102,5 | 263,5 sur 288, soit 91,5 % |
| Intérieur sans S12 | 24 | 11 | 127,5 contre 102,5 | 240,5 sur 264, soit 91,1 % |

La séparation est imparfaite. La plus petite étoile accompagnée mesure environ 100 pixels et la plus grande sans inscription 117,5. Les décimales proviennent de la demi-somme de deux dimensions estimées. Forcer une erreur de dix pixels vers le bas pour *toutes* les étoiles accompagnées et vers le haut pour les autres abaisse le score intérieur à 57,6 %. En doublant l’erreur pour les extrémités douteuses, il atteint 45,7 %. Le lecteur a déjà vu les mots, certaines lettres entrent dans les cadrages et le résultat reste descriptif.

Les sept centres cerclés sur sept coïncident avec un emplacement muni d’une inscription. Si l’on redistribue les inscriptions en excluant trois dessins à centre incertain, la fréquence d’un tel résultat va de 0,0011 sur tout f68r2 à 0,0574 sur les seules étoiles intérieures et 0,2632 à taille proche (0,5769 si on décale les classes). Dans ce dernier contrôle, seules treize étoiles d’une seule tranche font varier le résultat. Le contour central pourrait être plus facile à identifier sur les grands dessins. Il ne fournit pas de relation vérifiée avec l’écriture.

Sur le [troisième panneau](https://collections.library.yale.edu/iiif/2/1006196/4620,168,3060,3120/full/0/default.jpg), vérifié sur le cliché, des secteurs denses alternent avec des secteurs moins denses portant des inscriptions. Le groupe de sept près de `doaro` a une inscription collective plausible, et `oalcheol` se situe sous un trait qui mène au visage central. La grande étoile à sa gauche a une inscription propre, `dchol dal` ou `dchol,day`. La première partie évoque le `dchol` de f68r2.12. Le doute sur le blanc et les lectures anciennes `dchol!day` empêchent de le compter comme seconde occurrence d’un nom autonome assuré. Les secteurs n’offrent pas un autre panneau d’objets disposés de manière comparable. [Extraits et antériorité du rapprochement](../../2026-11-18-carte-sept-etoiles/voynich/LIEN.md)

[Plan de contrôle ajouté](ETOILES_TAILLE.md) · [Dimensions et réserves](taille/measurements.csv) · [Tailles](taille/sizes.csv) · [Comptage exact](taille/centres.csv) · [Strates](taille/strata.csv)
