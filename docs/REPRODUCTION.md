# Reproduire et vérifier

## 1. Vérifier l'édition

Depuis la racine du dépôt :

```bash
python3 tools/verify_snapshot.py
python3 tools/hydrate.py
```

Le premier programme recalcule les SHA-256 des fichiers de l'inventaire, en décompressant les gros fichiers en mémoire si nécessaire. Le second restaure ces fichiers à leur chemin historique. Il refuse d'écraser un fichier existant différent. Les octets restaurés sont identiques à ceux des archives sources.

Les empreintes historiques conservées dans chaque phase couvrent parfois des images omises ici. Une différence de périmètre avec ces manifestes n'est pas nécessairement une altération. L'inventaire de cette édition est `artifacts/file_index.json`.

## 2. Environnement

Python 3.12 a servi aux expériences. Le compilateur g++ avec C++17 est nécessaire aux solveurs C++. Node est nécessaire à l'audit de phase 11. Poppler sert à rendre les rapports PDF.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Les versions racines décrivent l'environnement de consolidation. Les fichiers `ENVIRONMENT.json`, `requirements.txt` et notices de chaque phase font autorité pour leur exécution historique. Le parcours des optimiseurs peut varier avec le compilateur ou les arrondis ; ne pas confondre cela avec une validation de lecture.

## 3. Choisir une phase

Lire d'abord son `README.txt` ou `LISEZ_MOI.txt`, puis son protocole et ses addenda. Les dossiers restent voisins. Certains scripts partent de leur dossier, d'autres du dossier parent : suivre les commandes de la notice de la phase.

Exemples de vérifications rapides, sans nouveau déchiffrement :

```bash
python3 voynich_phase15/src/controls.py
python3 voynich_phase17/src/crib_scan.py
```

Ces commandes réécrivent leurs résultats. Pour préserver la référence, travailler dans une copie ou une branche dédiée. Les commandes d'optimisation complètes sont plus longues. Certaines réutilisent des résultats présents : vérifier les options `--force` ou les instructions de suppression dans une copie avant de revendiquer une nouvelle exécution.

## 4. Images, modèles et ressources externes

Les sources photographiques Yale, les TIFF multispectraux et certaines matrices binaires ne sont pas inclus dans Git. Leur inventaire est dans `artifacts/omitted_binary_assets.json`. Les sources officielles sont décrites dans `docs/SOURCES.md` et les manifestes d'origine. Certaines petites figures dérivées sont également omises ; elles peuvent être régénérées lorsque les données sources correspondantes sont présentes.

Les archives de reproduction complètes déjà produites restent les ensembles les plus simples pour reproduire une phase dépendant d'images. Les modèles de langue binaires régénérables se reconstruisent avec les scripts de préparation de chaque phase. Aucun téléchargement de TIFF ou recalcul coûteux ne se lance automatiquement.

Pour la phase 17, la cryptanalyse utilise les deux fichiers IVTFF inclus. L'analyse spectrale requiert en plus `data/f116v_native_roi_22bands.npz`, ou les captures brutes référencées. Ne pas annoncer une reproduction spectrale si seule la cryptanalyse a été exécutée.

## 5. Portée de la validation de cette migration

La migration vérifie les archives ZIP utilisées, les octets des fichiers sélectionnés, les rapports PDF et les chemins de documentation. Elle ne réexécute pas les 17 séries de calculs. Les comptes rendus de vérification historique sont archivés dans chaque dossier `results/`.

La copie locale ZIP de phase 5 était illisible au moment de la consolidation. Les 285 fichiers de phase 5 présents dans l'archive valide de phase 6 ont servi de source de récupération. La provenance de chaque fichier est enregistrée, et le PDF de phase 5 a été conservé séparément. Aucun contenu absent n'a été inventé.

## Études des 12 et 13 décembre 2026

Depuis la racine, les deux contrôles rapides sont disponibles sans réseau.

```sh
python3 -B research/2026-12-12-initiales-masquees/src/audit.py
python3 -B research/2026-12-12-unites-de-lecture/src/audit_report.py
```

Le [guide des initiales masquées](../research/2026-12-12-initiales-masquees/REPRODUCTION.md) couvre ses 34 étapes et les examens visuels. Le [guide des unités de lecture](../research/2026-12-12-unites-de-lecture/REPRODUCTION.md) détaille les 88 étapes, les vérifications isolées, les caches de sources externes et la génération locale des planches et de la carte étoilée. Le contrôle historique `verify_snapshot.py` reste limité aux phases 1 à 17.

Sur une archive Git du code des deux études, les tests en mode `python3 -B -m unittest discover -s tests -q` passent dans les deux répertoires respectifs, 39 pour les initiales et 73 pour les unités. Le [test des grilles](../research/2026-12-12-unites-de-lecture/grille/RAPPORT.md), les [votes et alignements](../research/2026-12-12-unites-de-lecture/lectures/METHODS.md) et les [calculs de sensibilité](../research/2026-12-12-unites-de-lecture/echelles/METHODE.md) ont leurs propres commandes. La lecture d’une photographie et la validation d’une hypothèse linguistique ne font pas partie des tests automatisés.

Les deux recalculs isolés ont rendu [522 fichiers sur 522](../research/2026-12-12-initiales-masquees/verification-isolee.json) et [667 sur 667](../research/2026-12-12-unites-de-lecture/replay-01-88.json). Depuis la racine, `python3 -B research/2026-12-12-unites-de-lecture/audit_bilan.py` contrôle les chiffres de clôture et vérifie les empreintes des 88 dossiers. Ces vérifications reposent sur les données publiées, sans accès réseau.

## Seize études des 8 et 9 décembre 2026

Les seize études antérieures de `research/2026-12-08-…` à `research/2027-01-02-…` (hors initiales masquées et unités de lecture) ont chacune une section « Reproduction » dans leur `RAPPORT.md`. Elles demandent en plus : un compilateur C++ (`g++`), SciPy, et le téléchargement de textes latins et italiens dont les adresses et empreintes sont dans `research/2026-12-08-message-ou-generateur/SOURCES_LATIN.json` et `SOURCES_ITALIEN.json`. Les images Yale se récupèrent aux adresses de `voynich_resources/yale/image_index.json`. Aucune de ces chaînes n'a été rejouée d'un bout à l'autre dans un dossier neuf.
