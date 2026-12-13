# Vérifier les unités de lecture et les étiquettes

[Rapport](RAPPORT.md) · [Méthode](METHODS.md) · [Photos et contre-exemples](images/RAPPORT.md) · [Registre](SOURCES.json)

Utiliser les commandes depuis `research/2026-12-12-unites-de-lecture` dans une copie complète du dépôt. Ne pas désactiver les assertions Python. Les commandes de calcul écrivent hors du dépôt dans de nouveaux dossiers. Les illustrations et textes sources volumineux restent externes.

## Vérification rapide sans connexion

```sh
python3 -B src/audit_report.py
```

Bibliothèque standard uniquement. Les quatre contrôles recoupent les sorties du solveur, reconstituent les deux tables témoins atteignant 113 graphies, dénombrent les étiquettes et réévaluent le nombre de jonctions attendu par strate. Ils vérifient la cohérence des fichiers. Ils ne refont ni la recherche exhaustive ni les annotations sur les images.

## Recalcul des 88 étapes

Environnement vérifié sur macOS arm64 avec Python 3.14.6, NumPy 2.4.6, OpenCV 4.13.0, Apple Clang 21 en C++17 et `curl`. Les sources C++ se compilent dans le répertoire de travail. Selon la plateforme et les bibliothèques, les résultats en virgule flottante ou les coordonnées peuvent varier. Les comparaisons par empreinte incluent les arrondis.

- [SOURCES.json](SOURCES.json) fixe 21 entrées du dépôt, 77 fichiers externes de l’étude précédente et 288 ressources supplémentaires. Le fichier inclut les adresses d’origine et les contrôles d’intégrité propres à chaque source. Les tirages et partitions sont dans les scripts et les notes de protocole.
- Par défaut, `sources-voynich-2026-12-12` et `sources-unites-2026-12-12` sont au même niveau que la racine du dépôt. Les variables `VOYNICH_REFS` et `VOYNICH_MORE` permettent de choisir les deux dossiers. Les fichiers déjà présents sont contrôlés. Un échec d’empreinte ne justifie pas de remplacer la référence.
- Les scripts de l’[étude précédente](../2026-12-12-initiales-masquees/REPRODUCTION.md) et huit de ses résultats déclarés dans [detached.py](src/detached.py) sont des entrées. Les adaptations de la [carte de Ryan Allen](references/allen-2026-11-22/README.md) sont fournies pour conserver la version étudiée.

```sh
# Si les deux caches sont incomplets, télécharger les seules sources publiques absentes.
python3 -B src/inputs.py --download
# Hors ligne dès que les deux caches sont complets.
python3 -B src/inputs.py
python3 -B -m unittest discover -s tests -q
work=$(mktemp -d)
python3 -B src/detached.py --out "$work/recalcul" --jobs 2
```

La dernière commande prépare un arbre de travail sans le dossier `resultats` de cette étude. Les empreintes des sorties de référence sont conservées à part. Ce test prend plusieurs heures et demande assez de place pour une copie des caches et les fichiers intermédiaires. Les écarts par dossier sont dans `$work/recalcul/run/replay-01-88.json`. Un raccourci pour vérifier seulement les premiers calculs est `python3 -B src/reproduction.py --out "$work/court" --stop 6`, qui conserve l’accès aux originaux.

Le [premier contrôle isolé jusqu’à l’étape 68](replay-01-68.json) est identique sur les 575 fichiers de cette version. Le [premier journal](replay.json) s’arrête plus tôt. Ce sont des états de contrôle datés dans l’historique. La vérification des 88 étapes, lancée séparément, n’est pas incluse dans ces deux chiffres.

**Reproduction complète du 13 décembre 2026.** Les 88 étapes ont reproduit les 667 fichiers octet pour octet dans une arborescence qui ne contenait pas les sorties de cette étude. Le [journal](replay-01-88.json) indique l’environnement, les empreintes des scripts et les empreintes attendues et obtenues de chaque dossier. Les scripts des calculs sont identiques à ceux du dépôt. Les outils d’audit ajoutés après la préparation de la copie n’ont pas servi à produire les données. Le contrôle de départ a vérifié les 21 entrées du dépôt et les 77 et 288 fichiers des deux caches. Un premier lancement avait été arrêté par l’absence de `latin-library.zip` dans le cache sélectionné. Le calcul complet a repris à l’étape 1 dans un nouveau dossier avec les sources vérifiées.

Pour vérifier le [bilan final](BILAN_FINAL.md) sans télécharger les sources, exécuter `python3 -B audit_bilan.py` en plus de `python3 -B src/audit_report.py`. Ce [contrôle complémentaire](audit_bilan.py) recoupe les résultats des grilles, le cas où le lexique est incomplet, les cotations masquées, le *Lapidario*, les attaches des étoiles et les lectures concurrentes. Il vérifie également que les fichiers conservés dans `resultats` correspondent au journal. Les votes archivés et les corpus sélectionnés sont les mêmes. Cette reproduction interne laisse la validation historique et linguistique ouverte.

## Étude des images

Les sources [panneaux.json](images/panneaux.json) et [SOURCES.json](images/SOURCES.json) sont propres aux images. Les 93 panneaux représentent 90 fichiers photographiques et 186 références ou tables de positionnement. Certains fichiers sont aussi dans les caches précédents. L’enregistrement de 93 panneaux par programme ne vaut pas inspection de toutes leurs régions.

```sh
work=$(mktemp -d)
scans="$work/scans"
python3 -B images/artefacts.py --spec images/panneaux.json --freeze images/SOURCES.json --out "$scans" --download
python3 -B images/gallery.py --scans "$scans" --out "$work/planches.html" --manifest "$work/regions.json"
python3 -B images/star_guide.py --scan "$scans/1006196.jpg" --out "$work/etoiles.html"
python3 -B images/labels.py --out "$work/inventaire"
python3 -B images/measure.py --base images --out "$work/mesures"
python3 -B images/successor.py --out "$work/suite"
python3 -B images/across.py --positions images/eligibilite/scores.csv --calibration images/controle-jonction --out "$work/jonctions"
python3 -B images/witnesses.py --out "$work/temoins"
```

Pour réutiliser un dossier de 276 fichiers déjà présent, utiliser son chemin comme valeur de `scans` et omettre la ligne de collecte. Le dernier script exige aussi les deux caches des transcriptions. Ouvrir les deux pages HTML depuis le disque. Les liens vers Yale requièrent une connexion. Les scans intégrés au rendu original ne sont pas placés dans Git.

Le contrôle d’affichage et l’impression des huit planches emploient un Python muni de Playwright et PyMuPDF, avec Chrome. La génération des HTML n’a pas besoin du navigateur.

```sh
python3 -B images/verify.py "$work/planches.html" "$work/controle-impression"
python3 -B images/check_star.py "$work/etoiles.html" "$work/controle-etoiles"
```

Les jugements de forme faits avec les signes masqués sont des **données d’entrée**. La reproduction des tableaux à partir de ces votes ne constitue pas une nouvelle expertise des dessins. Les réserves sur les coordonnées et sur le masquage sont conservées dans le [contrôle des zones](images/CONTROLE_COUPES.md).

## Contrôles complémentaires du 13 décembre

Ces calculs ont leurs propres entrées et journaux. Le recalcul des étapes 1 à 88 ne les exécute pas. Utiliser les mêmes caches et un répertoire de sortie neuf. Conserver `scans` défini plus haut.

```sh
complement=$(mktemp -d)
python3 -B images/multiple.py --out "$complement/multiples"
python3 -B images/star_links.py --scans "$scans" --out "$complement/etoiles"
python3 -B images/neighbours.py --out "$complement/motifs"
python3 -B images/lapidaire/controle.py --root ../.. --out "$complement/pierres"
diff -rq images/multiples "$complement/multiples"
diff -rq images/rattachements "$complement/etoiles"
diff -rq images/voisinage/mesures "$complement/motifs"
diff -rq images/lapidaire/resultats "$complement/pierres"
```

Les quatre comparaisons ont donné des fichiers identiques. Les comptes des témoins et les sorties du manuscrit ont également été reproduits pour les [grilles](grille/RAPPORT.md), le [contrôle des tables](echelles/METHODE.md) et les [lectures concurrentes](lectures/METHODS.md). Cette dernière vérification emploie le fichier externe d’AI-MUSE et les JPEG des détails de Yale. Chaque guide indique les sources nécessaires et les limites du test.

Les commandes `python3 -B -m unittest discover -s tests -q` et `python3 -B src/audit_report.py` ont réussi sur une archive Git neuve. Les 73 tests de cette étude et les 39 de la précédente ne comprennent pas une nouvelle expertise visuelle.
