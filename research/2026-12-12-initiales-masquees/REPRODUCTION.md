# Reproduire l’étude du 12 décembre 2026

[Rapport en français](RAPPORT.md) · [Méthode en anglais](METHODS.md) · [Inventaire des entrées](SOURCES.json)

## Lire les résultats sans réseau

Depuis le dossier `research/2026-12-12-initiales-masquees`, même s’il a seulement été extrait du ZIP, exécuter la commande suivante avec un Python récent et sans l’option d’optimisation `-O`.

```sh
python3 -B src/audit.py
```

Cette vérification utilise la bibliothèque standard. Elle recoupe les lignes de prédiction et les scores, les blocs, les contrôles de clé et leurs verdicts, les limites sur les répétitions, les incertitudes et les comptes des journaux. Elle ne réentraîne aucun modèle. Pour vérifier aussi les octets des fichiers distribués, exécuter `shasum -a 256 -c SHA256SUMS.txt` depuis la racine de l’archive extraite.

## Retrouver la version du dépôt

La base Git est [de4f5e72ddb645c4b6a31a8dc12ba9d9d33261af](https://github.com/alxbouchard/voynich-research/tree/de4f5e72ddb645c4b6a31a8dc12ba9d9d33261af). La branche locale `recherche/initiales-masquees` ajoute seulement ce dossier d’étude. Le premier plan est dans `f278249`. Le fichier `initiales.bundle` du ZIP contient la suite de cet historique et requiert la base. Pour l’inspecter depuis une copie disposant de cette base, utiliser `git bundle verify /chemin/initiales.bundle` et `git bundle list-heads /chemin/initiales.bundle`. La copie de travail livrée contient déjà les ajouts.

Pour travailler ailleurs sans toucher à une copie active, on peut placer le dossier d’étude extrait dans une **nouvelle** copie de la base, sous `research/`. Pour récupérer aussi les commits, utiliser à la place, depuis une copie de la base où `refs/heads/lecture-initiales` n’existe pas, un répertoire de travail neuf et des chemins absolus adaptés.

```sh
git bundle verify /chemin/initiales.bundle
git fetch /chemin/initiales.bundle refs/heads/recherche/initiales-masquees:refs/heads/lecture-initiales
git worktree add /chemin/lecture-neuve lecture-initiales
```

Tous les exemples ci-dessous partent du dossier d’étude de la copie complète. Les liens relatifs vers les anciens travaux y trouvent leurs cibles. Les 19 entrées du dépôt et les 77 ressources externes figurent dans `SOURCES.json`. Les photos, les éditions de référence et les textes complets externes restent hors Git et hors du ZIP technique. Les HTML livrés séparément contiennent les photographies nécessaires à leur affichage hors ligne.

## Vérifier les entrées et le logiciel

Configuration des calculs sur ce Mac arm64, Python 3.14.6, NumPy 2.4.6, Apple clang 21.0.0 avec C++17. Le compilateur se choisit par `CXX` et vaut `c++` par défaut. Les programmes sont compilés dans des dossiers temporaires. Les tests unitaires et le recalcul nécessitent la copie de la base ou les dépendances déclarées. Les rapports HTML s’ouvrent hors ligne dans un navigateur récent. Leur impression automatique emploie Playwright Python et Google Chrome.

```sh
python3 -B src/sources.py
python3 -B -m unittest discover -s tests -q
```

Le chemin externe par défaut est `sources-voynich-2026-12-12` à côté de la racine du dépôt. On peut choisir un autre répertoire hors dépôt avec `--external /chemin/sources` sur les outils de sources, de recalcul et de rendu. La vérification ordinaire ne télécharge rien. Pour récupérer explicitement les entrées publiques manquantes, utiliser `python3 -B src/sources.py --external /chemin/sources --download` avec une connexion et `curl`. Les liens peuvent évoluer. Le programme refuse un fichier de contenu inattendu et ne remplace pas les fichiers présents. Pour les deux archives bibliques, une différence de conteneur ZIP est signalée séparément si le membre de texte reste identique.

## Recalculer les 34 étapes

```sh
python3 -B src/replay.py
```

Par défaut, les sorties temporaires sont comparées par chemin et SHA-256 puis nettoyées. Pour conserver les journaux et l’ensemble des sorties dans un emplacement neuf hors du dépôt, utiliser par exemple les commandes suivantes.

```sh
travail="$(mktemp -d)"
python3 -B src/replay.py --work "$travail/calcul" --report "$travail/comparaison.json"
```

`--start` et `--end` donnent un intervalle inclusif. Certains calculs relisent d’autres étapes du même dossier. Pour reprendre à une étape précise, les sorties préalables qu’elle lit doivent être disponibles et son propre dossier ne doit pas encore exister. Les programmes de cette étude ne remplacent pas les résultats de référence. Les sorties numériques peuvent varier avec la plateforme, les bibliothèques ou le compilateur.

Les [404 premières sorties](replay.json), les [57 suivantes](replay-complement.json) et les [61 dernières](replay-q.json) ont été comparées aux références. Un [second recalcul intégral](verification-isolee.json) dans une copie contenant seulement l’étude et les 19 entrées déclarées du dépôt, avec accès aux sources externes locales, a retrouvé les 522 fichiers à l’octet près. Les journaux indiquent les versions et les empreintes des scripts d’entrée. Les deux exécutions partagent le même matériel et le même logiciel. L’intégrité de l’archive historique peut être vérifiée séparément par `python3 -B ../../tools/verify_snapshot.py`. Cette dernière vérification porte sur les fichiers archivés. Les expériences antérieures du projet n’ont pas été intégralement rejouées.

**Étapes historiques 26 et 28.** Le script de recalcul rétablit temporairement les deux anciennes versions par une substitution unique et en vérifie l’empreinte avant exécution. Les sorties 26 et 28 conservent les erreurs décrites dans la [note de correction](protocoles/18-corrections.md). Les étapes 27 et 29 servent au rapport. Le recalcul du registre 30 contrôle les fichiers, le repérage et les références aux transcriptions. L’inspection visuelle initiale a été faite par l’assistant, sans avis paléographique indépendant. Le recalcul ne répète pas cette inspection.

## Régénérer les documents

```sh
sortie="$(mktemp -d)"
python3 -B src/render.py --out "$sortie"
python3 -B src/print_reports.py "$sortie" --preview "$sortie/apercus"
```

La dernière commande est facultative et doit utiliser un Python équipé de Playwright. Elle lance Chrome en local, refuse les requêtes externes, vérifie les 144 lignes du tableau pour les huit configurations, le zoom, les codes de la fiche, un export JSON d’essai, les largeurs de 390 et 1 240 pixels et les marges d’impression. Elle génère deux PDF A4. La pagination et les métadonnées PDF peuvent varier selon le logiciel. Les PDF et les HTML de présentation sont extérieurs aux 522 fichiers de résultats. Les vues HTML emploient des fenêtres SVG sur les JPEG d’origine. Elles n’ajoutent aucun trait à l’écriture.

## Recueillir deux relectures

1. Donner uniquement `Voynich-relecture-2026-12-12.html`, ou sa version papier, à chaque lecteur sans montrer le registre, les propositions et le rapport. Les fenêtres cadrent un emplacement sans prétendre à une anonymisation du feuillet. Demander une note si le passage est reconnu.
2. Recueillir les lectures séparément, avant toute discussion. Les réponses restent locales. L’enregistrement du formulaire télécharge un JSON et doit précéder la fermeture. Les codes personnels sont facultatifs. Ne pas recueillir d’informations identifiantes inutiles.
3. Conserver les deux fichiers hors du dépôt. Utiliser des chemins adaptés et une destination nouvelle. Le programme de comparaison ne consulte aucun corrigé.

```sh
python3 -B src/review.py /chemin/lecture-a.json /chemin/lecture-b.json --out /chemin/accords.json
```

Le programme refuse deux fichiers identiques, deux codes identiques non vides, les identifiants dupliqués et les exports d’une autre fiche. Il exige les seize emplacements, qui peuvent être laissés sans réponse. Un accord littéral exige deux chaînes identiques en lettres minuscules sans marque d’incertitude, chacune de confiance moyenne ou forte. Les repères à revoir, réponses incomplètes, cas indécidables et désaccords restent distincts. Les deux avis doivent avoir été recueillis indépendamment, ce qu’un programme ne peut certifier. Les notes et les chaînes originales restent dans le fichier de comparaison.

Après gel des deux avis, comparer au [registre des 19 régions](resultats/30-images/registre.json) par code. Conserver également les cas illisibles. Si l’inspection d’un autre scan modifie un avis, enregistrer séparément la nouvelle vue et le motif du changement. Les 16 extraits ont été choisis pour documenter des difficultés. Ils ne constituent pas un échantillon aléatoire. Aucune véritable réponse externe n’a été obtenue durant cette étude.
