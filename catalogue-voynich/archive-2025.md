# Explorations de mars 2025

[Accueil](README.md) · [Corrections](corrections.md) · [Premières campagnes](campagnes.md) · [Catalogue CSV](catalogue.csv)

27 fiches. Le journal signale un chargement incomplet du corpus, des représentations incohérentes des n-grammes, des descriptions de clés contradictoires et des exemples de signes nuls non reproduits. Les intitulés décrivent la fonction du code. Ils ne certifient ni son exécution ni un résultat.

| Script | Méthode |
| --- | --- |
| `1_analysys.py` | Nettoyage, segmentation en morphèmes supposés et substitution. |
| `2_analyzing_the_frequency.py` | Comparer les fréquences après substitution. |
| `3_pattern_finder.py` | Repérer des motifs et des n-grammes après substitution. |
| `4_freq_ngram.py` | Mesurer les fréquences de lettres et de groupes de lettres. |
| `5_keys_validation_ngram.py` | Trier les clés candidates par profils de n-grammes. |
| `6_vc1_pattern_finder.py` | Chercher des motifs dans la variante VC1. |
| `7_verify_et_count.py` | Compter la séquence latine attendue après traitement des signes nuls. |
| `8_compute_freq_ngram.py` | Recalculer les distributions après modification de la substitution. |
| `9_ngram_again.py` | Comparer une nouvelle série de distributions de lettres et de n-grammes. |
| `10_compute_freq_ngram_ctx_y.py` | Introduire une substitution du signe y qui dépend du contexte puis recalculer les distributions. |
| `10_voynich_compute_freq_ngram.py` | Calculer les fréquences et les n-grammes après substitution. |
| `11_ngram_again.py` | Reprendre les n-grammes avec une valeur contextuelle du signe y. |
| `12_compute_freq_ngram_ctx_y.py` | Chercher des motifs après application de la règle contextuelle dans la variante affinée. |
| `13_et_count.py` | Recompter la séquence latine attendue après substitution et traitement des signes nuls. |
| `14_pattern_finder.py` | Rechercher des séquences répétées dans une variante affinée de la clé. |
| `15_ngram_ctx_y.py` | Évaluer les distributions obtenues avec la règle contextuelle. |
| `16_voynich_pattern_finder_ctx_y.py` | Rechercher les motifs de la variante 8 de la substitution. |
| `17_compute_freq_ngram_ctx_y.py` | Comparer les fréquences des variantes successives de la règle contextuelle. |
| `18_compute_freq_ngram_ctx_y.py` | Recalculer les n-grammes après révision de la règle contextuelle. |
| `19_pattern_finder_ctx_y.py` | Chercher les motifs de la variante 12 de la substitution. |
| `20_new_dataset_emerged.py` | Construire une nouvelle projection du corpus par substitution contextuelle. |
| `21_attack_dataset_with_latin.py` | Comparer au latin par écart de fréquences et présence dans le dictionnaire. |
| `22_ga_time.py` | Optimiser une substitution par algorithme génétique avec scores de fréquence et de lexique. |
| `23_ga_new_one.py` | Réviser la recherche génétique avec un score logarithmique de n-grammes. |
| `24_compute_freq_ngram_ctx_y.py` | Calculer les fréquences et les n-grammes de la substitution contextuelle. |
| `24_pattern_finder_ctx_y.py` | Extraire les motifs de la substitution contextuelle en complément des fréquences. |
| `25_ntlk_time.py` | Combiner les fréquences, les n-grammes et les correspondances au dictionnaire dans la dernière variante. |
