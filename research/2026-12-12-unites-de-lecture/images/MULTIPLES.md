# Quand plusieurs tiges interrompent une ligne

**Les deux rapprochements dépendent de l’endroit où on s’arrête.** Dans les 1 048 lignes H de [l’étude des paires](TRAVERSEE_RESULTAT.md), 29 triplets et 8 quadruplets sont lisibles entre coupures consécutives `<->` communes à ZL et IT. Les fenêtres se chevauchent. Seuls 11 triplets et les 8 quadruplets couvrent leur série entière, sans rupture voisine même douteuse. Aucun des 19 ne revient en un groupe dans la prose concordante. Le [lexique extérieur](multiples/inventory.json) à deux bifeuillets plafonne à neuf signes. Quinze séries dépassent ce plafond et trois ont neuf signes, longueur qui ne compte que deux graphies de référence.

| Les deux seuls triplets commençant par `s` isolé | Ce qui suit | Autres découpes |
|---|---|---|
| f26r.8, `s+ok+ol` donne `sokol` une fois, f78r.11 | Quatrième groupe `ytedy` en ZL, `otedy` en IT | `ok+ol` donne déjà `okol` sur neuf bifeuillets extérieurs. |
| f36r.5, `s+o+r` donne `sor` sur neuf bifeuillets extérieurs | Avec `chy`, aucun `sorchy` en un groupe | `s<->or` en f22v.10 et `s.or` en f51r.15, f54r.3 et f96r.4. En f6v.15, ZL lit `s.or.chy`, IT `s.os.chy`. |

**Aucun témoin strict pour ces deux triplets.** Sur 2 713 triplets et 1 779 quadruplets à espaces ordinaires sans coupure adjacente, [l’appariement des paires](multiples/comparisons.csv) conserve trois triplets face à six témoins et aucun quadruplet. Même dans les 2 334 lignes P0 concordantes, aucun triplet ordinaire ne reproduit les longueurs 1+2+2 ou 1+1+1.

Le filtre de ligne compte. [À des rangs différents](multiples/shapes.csv), les deux éditions donnent `s<->dy<->dy` en f26r.9, sans `sdydy`. Hors H, elles donnent aussi `r.or.ol` en f101r.2 et `o.l.r` en f111v.18. Ces espaces ordinaires produisent eux aussi des formes attestées sur un et deux autres bifeuillets, `rorol` et `olr`. Ces lignes exclues éclairent la sélection.

À relire ensemble avec f26r.8, les deux seuls [`s` avant coupure](multiples/s.csv) hors H donnent `s<->okoldy` et `s<->ok.oleees` en f88r.26 et f99v.10. Ce sont des débuts de groupes plus longs. Toutes ces recherches ont été choisies après observation. Aucune n’établit une frontière de mot.

[Calcul](multiple.py) · [Fenêtres et exclusions](multiples/windows.csv) · [Espaces](multiples/spaces.csv) · [Sous-suites](multiples/pieces.csv) · [Autres découpes](multiples/traces.csv) · [Cinq transcriptions](multiples/passages.csv)

Depuis ce dossier, avec les sources de [witnesses.py](witnesses.py), lancer `python3 multiple.py --out /tmp/multiples-nouveau` vers un dossier inexistant.
