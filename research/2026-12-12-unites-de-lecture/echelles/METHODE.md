# Ce que change un mot absent du répertoire

Ce contrôle utilise les 826 formes des 8 790 positions retenues. Chaque groupe donne toujours une sortie non vide et chaque signe garde la même valeur. Une forme hors répertoire compte une fois dans `missing_types`, et ses occurrences comptent toutes dans `missing_mass`. Plusieurs de ces formes peuvent produire la même graphie. La colonne `distinct` compte toutes les graphies produites, y compris celles qui manquent au répertoire.

**La borne de 113 dépend de la couverture intégrale.** Avec une seule forme source hors répertoire, une table produit déjà 128 graphies. Nous ne connaissons pas le maximum dans ce cas. Les exemples restent beaucoup moins diversifiés que les 627 blocs lisibles de comparaison.

[Calcul de référence](../RAPPORT.md) · [Tables vérifiées](release/tables.csv) · [Comparaisons](release/controls.csv) · [Certificat](release/summary.json) · [Programme](sensitivity.py)

## Reproduction

Le script autonome `sensitivity.py` emploie uniquement la bibliothèque standard de Python 3.10 ou ultérieur. Lancer depuis la racine du dépôt avec un dossier de sortie neuf. Les variables `EXTERNAL` et `MORE` désignent les répertoires de sources de l’étude. `LEXICON` est le fichier `work/74/expanded.txt` de la reproduction.

```sh
STUDY=research/2026-12-12-unites-de-lecture
python3 -B "$STUDY/echelles/sensitivity.py" \
  --study "$STUDY" --lexicon "$LEXICON" \
  --external "$EXTERNAL" --more "$MORE" \
  --zl voynich_20261028/data/ZL3b-n.txt --out "$OUT"
```

Les fichiers de sortie sont `tables.csv`, `controls.csv` et `summary.json`. Le script contrôle les empreintes du lexique, de ZL, des sources employées, du masque, des bifeuillets et des 1 254 séquences extraites. Il ne relance aucune énumération C++.

## Bornes avec une ou deux formes absentes

On réutilise l’exhaustivité des étapes 74, 77 et 78. Supposons les sept signes `qokCedy` non muets. Les 69 tables qui passent les six formes et les 836 qui passent les neuf manquent chacune au moins six des 85 formes. Avec au plus deux échecs, il faut donc toucher les deux ensembles. Une seule absence serait `qokCedy`. Les 124 paires possibles comportent toutes au moins deux signes communs.

Masquer l’un de ces signes laisse tous les groupes ne le contenant pas dans le répertoire. L’étape 78 autorise une valeur libre à chaque occurrence masquée. Ce relâchement conserve nécessairement toute vraie solution. Joindre ces tables partielles par deux signes masqués différents, en exigeant le même sens et les cinq autres valeurs identiques. Les 192 lignes retenues donnent 63 tables distinctes. Chacune échoue au moins cinq fois. Un des sept signes doit donc être muet.

Après effacement d’un tel signe, les groupes identiques donneront toujours la même sortie. Le plus grand nombre de formes réduites sur ces sept essais est 750. Il s’agit d’un majorant. La table directe de l’étape 86 avec le seul changement `S = s` produit 128 graphies, dont une absente, `lsi`, issue des trois occurrences de `sshedy`. Le maximum avec une ou deux formes absentes est donc compris entre 128 et 750. Avec couverture intégrale, les deux témoins de 113 sont vérifiés, le calcul du plafond reste celui des étapes 85 à 87.

## Budgets en positions

Le script cherche des exemples à 1, 2, 3, 4 et 5 % des 8 790 positions, arrondis vers le bas. Il conserve les valeurs initiales ou essaie le vide, une des 22 lettres normalisées ou une paire sur `iusax`. Le critère maximise la diversité puis minimise la masse hors répertoire. Une recherche choisit le meilleur changement unique à chaque tour, quatre autres parcourent les signes dans les deux ordres à partir des deux témoins publiés. Chaque série reprend la meilleure table de son propre budget précédent. Ces essais exploratoires donnent des minorants de 210, 269, 277, 324 et 325 graphies. Leur recherche locale ne démontre aucune optimalité.

## Deux comparaisons

Dans chacun des 627 blocs de 10 732 mots, les colonnes `fixed_` appliquent le masque du Voynich. Les colonnes `own_` retiennent les mots du bloc présents sur au moins deux bifeuillets simulés, sans exclusion des mots d’une lettre. Les effectifs vont alors de 6 392 à 9 930. Les 113 mots les plus fréquents couvrent au mieux 6 597 des 9 067 positions du début de 1 Chroniques en italien, soit 72,76 %. Les deux découpages se recouvrent.

Les colonnes `fixed_min_errors` donnent des minorants de désaccords à positions alignées. Soient N types sources, U types témoins et V, T leurs cumuls d’effectifs décroissants, avec un zéro initial. Toute fusion préserve au moins V(j) occurrences dans ses j résultats les plus fréquents, d’où au moins V(j) − T(j) écarts. Pour les j mots témoins les plus fréquents, prendre m* minimal tel que V(m*) ≥ T(j). Si m types sources leur sont affectés, il manque au moins max(0, T(j) − V(m)) positions dans cette tête et au moins max(0, U − j − N + m) graphies en dehors. La somme vaut au moins U − N + m* − j. On maximise ces deux bornes sur j. La variante `with_silence` prend le minimum sur les sept effacements possibles. Aucun de ces désaccords ne mesure en lui-même un défaut de couverture lexicale.
