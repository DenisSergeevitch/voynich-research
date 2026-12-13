# Bilan des expériences

**Aucune traduction validée.** Ce tableau résume les rapports archivés. Il ne constitue pas une nouvelle réplication des expériences.

Le [bilan des deux études des 12 et 13 décembre](../research/2026-12-12-unites-de-lecture/BILAN_FINAL.md) complète le tableau historique. Il comprend les essais de récupération sur textes connus, les résultats sur les dessins, les conditions de la borne de 113 graphies et le motif de l’arrêt.

| Phase | Question et travail exécuté | Résultat principal | Limite ou correction |
|---|---|---|---|
| 1 | Vérifier les transcriptions et une démonstration antérieure ; structure du texte ; contrôle Naibbe. | Le mot `qokeedy` est absent de f1r dans ZL et IT, contrairement à l'extrait de démonstration. Un contrôle Naibbe restitue 52 641 lettres à clé connue. | La démonstration initiale ne porte pas sur le texte annoncé. Une récupération à clé connue ne résout pas une clé inconnue. |
| 2 | Substitutions simples, deux langues, 30 configurations ; inventaire des légendes. | Contrôle latin : 28 639/28 641 lettres ; italien : 109 933/109 933. 729 loci de légendes inventoriés. | Aucune lecture du manuscrit ; sélection de variantes exploratoire. |
| 3 | Pilote de transcription et comparaison sur 12 pages. | 384 loci comparés, huit zones d'image examinées avec les transcriptions. | Relecture non aveugle par l'assistant ; `okols` dépend d'une séparation incertaine. |
| 4 | Substitution homophonique fixe, 16 configurations et 16 mélanges. | Contrôles : 96,784 % en latin, 100 % en italien. | Une sortie latine erronée obtient un meilleur score que le texte exact. Le score ne certifie pas la lecture. |
| 5 | Unités d'une ou deux lettres, quatre inventaires CV/VC. | Huit contrôles et 64 essais réels/témoins ; les 32 clés Voynich retenues violent au moins une contrainte de redécoupage réservé. | Inventaires orthographiques restreints, pas syllabification historique complète. |
| 6 | Corriger la contrainte de découpage ; analyser les voisinages. | 80 exécutions nouvelles. Contrôles latins >99,85 %, italiens 100 %. 14/32 sorties Voynich respectent aussi le découpage réservé. | La conformité au modèle ne donne pas de sens. Dépendances locales compatibles avec plusieurs mécanismes. |
| 7 | Prédire les espaces nets hors cahier ; regroupements sans espaces. | F1 : 0,900 ZL et 0,893 IT. BPE64 traverse 19,88 % des espaces incertains ZL contre 2,52 % des nets. | Bonne prédiction graphique également possible sur un chiffre et un générateur sans message. |
| 8 | Transférer le modèle aux espaces incertains ; vérifier des images. | 716/1 089 accords avec IT, contre 700 pour « toujours séparer ». | Les scores extrêmes ne sont pas des probabilités fiables de lecture correcte. Aucune correction automatique. |
| 9 | Prédire l'initiale suivante à partir de la finale précédente. | Gain du modèle partagé : 0,082 à 0,202 bit par cible selon transcription et groupe. | Deuxième modèle ajouté après diagnostic ; gain prédictif, sans phonétique ou sens. |
| 10 | Deux alphabets, changement à l'initiale après EVA `y`. | Modèle restreint final : 99,986 à 100 % des lettres des huit contrôles. Aucun déchiffrement Voynich. | Les premiers modèles échouent à la calibration ; ils restent archivés. Le modèle final exclut homophonie et changements de segmentation. |
| 11 | Exécuter et auditer deux décodeurs publics, Scott Schechter et ZFD. | Couvertures et plusieurs scores restent identiques après permutations des sens. | Ces métriques ne valident pas les significations. Le test ne réfute pas tous les arguments historiques des auteurs. |
| 12 | Propager les règles de suppression de Scott depuis 18 mots ; contrôler des formes latines. | 15,97 % à 18,85 % de couverture selon variante. 95 lectures changent lorsque la suppression précède le glossaire. | Les 18 sens de départ ne sont pas confirmés. Le test n'implémente pas tout le système. |
| 13 | Adapter CSA_OptMatcher et tester l'appariement lexical. | 64/64 mots réservés pour substitution simple et signe muet ; clés Voynich instables dans 7/8 cas. | Lexiques et budgets restreints ; aucune segmentation phonétique conjointe. |
| 14 | Vérifier les légendes pharmaceutiques et leur rapport à la prose. | Test de correspondance locale exacte : p=0,279 ZL et 0,193 IT. | Correspondances graphiques sans sens établi ; identifications d'objets prudentes. |
| 15 | Apprendre de courtes transformations entre légendes et prose, avec feuillet exclu. | Les quatre configurations dégradent le contraste par rapport à l'identité ; 17 280 ajustements avec 720 permutations. | Six feuillets seulement. Ce résultat ne réfute pas toutes les morphologies ou tous les liens texte/image. |
| 16 | Examiner f116v, f104r et la table partielle en marge de f1r. | Une correspondance `aror/sheey` avec espace incertain apparaît hors marge. La table f1r couvre environ 40 % des occurrences retenues. | Rapprochement déjà publié ; couverture de signes, pas traduction. |
| 17 | Traiter 22 bandes de f116v ; tester le motif hypothétique `six marix morix vix`. | Ambiguïté initiale persistante. Aucun alignement bijectif ; quelques alignements homophoniques sans espaces. | Le texte supposé clair n'est pas assuré. f104r échoue à l'extension testée ; f79r ne reproduit pas tout l'agencement marginal. |
| 18 | Tables de substitution distinctes à l'initiale ou à la finale des mots. | Seize contrôles passent. Le critère exploratoire est atteint pour finale / modèle latin. | Autorise une nouvelle étude, pas une identification de langue. |
| 19 | Les générateurs sans message reproduisent-ils le signal des finales ? | 4 textes de Markov sur 6 et l'échantillon Timm–Schinner satisfont le critère. | Le signal de phase 18 n'est pas spécifique d'un message. Ne prouve pas l'absence de sens. |
| 20 | Clés inconnues et espaces supprimés. | 1/12 contrôle satisfait les deux critères. | Calibration échouée ; aucun essai sur le Voynich. |
| 21 | Découpage avec mots inconnus. | 5/12 contrôles passent, contre 0/12 pour le modèle fermé. | Seuil de 12/12 non atteint ; aucun essai sur le Voynich. |
| 22 | Correction prudente des fusions de mots. | 0 séparation rétablie, 0 fausse coupure ; 6/12 avant comme après. | Aucun gain ; aucun essai sur le Voynich. |
| 23 | Ce qui distingue les étiquettes de la prose. | Les débuts d'étiquettes ont une structure distincte, retrouvée dans plusieurs cahiers. | Effet des finales sensible au comptage ; réserves déjà vues. |
| 24 | Associations entre mots face à des générateurs sans message. | Le critère sépare les codes bijectifs des mécanismes de copie ; le Voynich ne le franchit dans aucune variante. | Ne distingue pas un message de tous les générateurs. |
| 25 | Étiquettes répétées et traits des dessins. | Contraste −0,019, p = 0,625. | Cinq folios sur six requis ; échantillon insuffisant. |
| 26 | Faisabilité d'un nouveau test image–étiquette. | Au plus 64 affectations possibles, sous les 100 exigées : test non relancé. | Borne propre au dispositif de phase 25. |
| 27 | Invariant que les clés positionnelles ne peuvent pas corriger. | Les huit échantillons Voynich restent hors des bandes des textes témoins. | Des messages réels avec suffixe nul sortent aussi des bandes. |
| 28 | Décoder avec signes ajoutés ou lettres à plusieurs signes. | 22/24 contrôles retrouvent le passage de transfert. | 24/24 exigés ; aucune application au Voynich. |
| 29 | Signes rares, abstention et ambiguïté des unités. | 5/24 lectures exactes ; 18 variantes restent ambiguës. | Calibration non validée. |
| 30 | Quels indices permettent de retrouver une règle de lecture ? | 20/20 règles retrouvées avec 26 mots clairs alignés et 9 mots témoins. | Aucun alignement de ce type n'existe pour le Voynich. |
| 31 | Les noms de mois fournissent-ils un alignement ? | Dix diagrammes sur douze n'ont aucune légende autonome dans la région définie. | Aucune paire claire–chiffrée authentifiée. |
| 32 | Coupures d'avril : trois lectures IA séparées. | Les deux coupures restent non résolues. | Lecteurs IA, pas trois expertises humaines indépendantes. |
| 33 | Les conclusions résistent-elles aux deux découpages ? | Aucune forme commune aux étiquettes d'avril ne résiste aux quatre combinaisons. | Ne tranche pas le découpage correct. |
| 34 | Variante a/o croisée avec les découpages. | Aucune forme commune ne résiste aux huit combinaisons. | Explique une dépendance à la transcription, sans la résoudre. |
| 35 | Coupure okealar / okeal.ar. | Ne change aucune correspondance d'avril dans les seize variantes. | Toutes les comparaisons ne sont pas invariantes. |
| 36 | Équivalence de signes en début de ligne. | 3/12 contrôles positifs, contre 10 requis. | Calibration non validée ; non appliquée au Voynich. |
| 37 | Correction de la règle de phase 36. | Douze clés stables retrouvées, mais une clé mélangée acceptée et 18 mots erronés. | Échec du contrôle de fiabilité ; non appliquée au Voynich. |
| 38 | Table publiée de Caspari et Faccini. | Plus de correspondances italiennes que 198 variantes de clé, mais taux comparables sur six textes sans message. | Hypothèse conservée, non validée. |
| 39 | Lire les abréviations avec des références médiévales. | 260/350 expansions concordantes (74,29 %), couverture 9,45 %. | Seuil prévu manqué. |
| 40 | Cinq lectures astronomiques de Caspari et Faccini. | Compatibles avec une clé partielle dans une seule des huit configurations. | N'établit pas que ces mots sont ceux du manuscrit. |
| 41 | Le cercle répété de f57v fournit-il une clé ? | EVA `f` et `p` occupent la même place dans les répétitions. | Observation déjà publiée par Stolfi ; aucune valeur phonétique. |
| 42 | Signes marginaux de f49v comme compteurs. | Les règles de comptage échouent dans les deux transcriptions. | Retire une famille précise de candidats. |
| 43 | Audit de la proposition Stalnecker. | Les modules reproduisent les résultats annoncés. | Ces résultats ne vérifient pas les valeurs phonétiques ; décodeur décisif absent. |
| 44 | Lectures séparées de la marge de f17r. | Trois agents IA s'abstiennent de toute lecture continue. | `oteeeon.oiil` ni confirmé ni réfuté. |
| 45 | Plantes répétées et étiquettes. | Trois étiquettes absentes à l'identique des passages associés ; proximité approximative au premier rang sur douze. | Trois ou quatre changements de caractères, sans règle démontrée. |
| 46 | Transfert aux autres rapprochements de plantes. | L'avantage de phase 45 n'est pas retrouvé sur neuf étiquettes. | Aucun mot traduit. |
| 47 | Naibbe sans clé, espaces ni extrémités imposés. | Le répertoire publié rejette 404/3 151 lignes ZL et 807/4 051 lignes IT. | Ne réfute pas un autre répertoire ou la famille entière. |
| 48 | Audit du décodeur public CMM. | Des chaînes sans message obtiennent environ 99 % d'accord lexical. | Le score est circulaire ; les sorties publiées sont reproduites. |
| 49 | Recherche de clés homophoniques avec CTTS. | Huit clés témoins retrouvées sans erreur ; les huit candidats Voynich échouent au filtre fixé. | Pas le solveur syllabique de Lasry (2024). |
| 50 | Moteur phonétique de Luo retrouvé et exécuté. | `ExtractModelV2` tourne sur CPU ; trois apprentissages courts sur mots artificiels. | Capacité d'exécution, pas reproduction de l'expérience publiée. |
| 51 | Calibration du moteur de Luo sur langues connues. | Deux des cinq essais atteignent 3 000 étapes après relance à budget accru. | Critère à cinq essais indéterminé ; le Voynich n'entre pas dans l'essai. |

Les lignes 18 à 51 résument l’en-tête de chaque `RAPPORT.md`. Les 85 études thématiques sont dans [DECOUVERTES](../DECOUVERTES.md).

Les pourcentages de contrôles ne décrivent jamais le pourcentage de Voynich décodé.

## Ce qui reste inconnu

La langue, la fonction des unités graphiques, le statut linguistique des espaces, la présence d'un message récupérable, le mécanisme éventuel de codage et le sens des mots étudiés restent indéterminés dans ce dossier.

## Résultats de phase 17 à ne pas surinterpréter

Le test homophonique sans espaces sur ZL en EVA littéral trouve 37 fenêtres compatibles avec le motif. Des mélanges internes aux paragraphes en donnent de 2 à 10 sur 32 essais, moyenne 6,71875. Cette différence peut refléter la structure répétitive du manuscrit. Le diagnostic est ajouté après observation et n'identifie aucune valeur phonétique.

Le rapprochement historique avec `erex + arex + rymex`, étudié par Jones et Olsan, est une analogie de genre avec des charmes, pas une clé ni une attestation de la formule exacte supposée sur f116v.
