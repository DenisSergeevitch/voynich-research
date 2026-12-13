# Sources, crédits et accès aux ressources

## Dossier de documentation partagé

[Documentation de recherche sur Google Drive](https://drive.google.com/drive/folders/1bHdug2Ng5kM1uNuCQiDq9LqFK9kDE2hm?usp=sharing), dossier fourni par Alex. Ce lien donne accès à sa collection documentaire ; les droits d'accès dépendent du partage Google Drive. Le contenu de ce dossier n'a pas été réinventorié lors de l'ajout du lien. Les empreintes ci-dessous concernent les sources effectivement archivées dans le projet.

Les manifestes de chaque phase contiennent les versions, les SHA-256, les commits et le niveau d'accès effectivement obtenu. Cette page est un point d'entrée ; une référence ne signifie pas que tous ses résultats ont été reproduits.

## Manuscrit et transcriptions

- [Yale, collection numérique MS 408](https://collections.library.yale.edu/catalog/2002046).
- [Manifeste IIIF officiel Yale](https://collections.library.yale.edu/manifests/2002046).
- [René Zandbergen, transcriptions et conventions](https://voynich.nu/transcr.html).
- [Répertoire des données IVTFF](https://voynich.nu/data/).
- [Rapport McCrone, analyse des matériaux de 2009](https://library.yale.edu/sites/default/files/2026-06/voynich_analysis.pdf).
- [Zyats, Hodgins et Barabe, résumé de communication de conservation, 2012](https://cool.culturalheritage.org/coolaic/sg/bpg/annual/v31/bpga31-15.pdf). Il s'agit d'un résumé d'une page.

Transcriptions principales : ZL3b-n et IT2a-n. Les en-têtes et crédits d'origine sont conservés. Les deux sources transcrivent le même objet. Les filtres diffèrent selon les expériences.

## Imagerie multispectrale

- [Lisa Fagin Davis, présentation de la mise à disposition des images, 2024](https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/).
- [Dossier public des ressources multispectrales](https://drive.google.com/drive/folders/1mNQGKQDSCR4M_c2M2JrsU5soghvYwMig).

Crédit : **The Lazarus Project and The Chester F. Carlson Center for Imaging Science at Rochester Institute of Technology** ; **Beinecke Rare Book & Manuscript Library MS 408**, avec le folio concerné.

L'acquisition de ressources réalisée pour ce projet comprend les 213 vues JPEG Yale, le fac-similé PDF de 214 pages (page de catalogue comprise), 25 JPEG multispectraux traités, un TIFF traité de f116v, six JPEG en couleur naturelle et une sélection de 25 TIFF bruts. Ces derniers comprennent 22 captures de f116v et trois de f1r. Il ne s'agit pas de l'intégralité des captures brutes publiques.

La phase 17 utilise les 22 captures de f116v. Ses transformations améliorent le contraste relatif ; elles ne constituent pas une calibration de réflectance ni une identification chimique des encres.

## Méthodes et programmes étudiés

- Michael A. Greshko, [The Naibbe cipher](https://doi.org/10.1080/01611194.2025.2566408). Code et matériel de contrôle attribués dans les phases concernées.
- Torsten Timm et Andreas Schinner, [A possible generating algorithm of the Voynich manuscript](https://doi.org/10.1080/01611194.2019.1596999). Un échantillon public est utilisé ; cela ne reproduit pas toutes les variantes du générateur.
- Fabio Tamburini, [article Frontiers in AI](https://doi.org/10.3389/frai.2025.1581129) et [CSA_OptMatcher](https://github.com/ftamburin/CSA_OptMatcher), [EditDistanceWild](https://github.com/ftamburin/EditDistanceWild). Adaptation et corrections CPU documentées en phase 13.
- [Scott Schechter, voynich-decoded](https://github.com/scott-schechter/voynich-decoded/tree/71f2f3c91e9113d285ab21e024f1dd70c1f43c44). Audit des phases 11 et 12 sur ce commit figé.
- [ZFD](https://github.com/denoflore/ZFD/tree/3f030a9293b8db15dc2c7b0d0e7c703e71711f62). Audit de phase 11 ; les conditions de redistribution du code et des traductions sont distinctes.
- [Rozanova et Temerev, prépublication 2608.17096](https://arxiv.org/abs/2608.17096). Tests connexes en phase 7, sans réplication intégrale revendiquée.
- [Zhang et Sheng, prépublication 2610.34499](https://arxiv.org/abs/2610.34499). Résumé consulté dans les travaux antérieurs ; protocole complet et code non reproduits dans ce projet.

## Marginalia et comparaisons historiques

- [Koen Gheuens, discussion des formes de f116v, 2023](https://herculeaf.wordpress.com/2023/08/28/f116v-most-likely-readings-based-on-glyph-shapes/).
- Peter Murray Jones et Lea T. Olsan, [Performative Rituals for Conception and Childbirth in England, 900-1500](https://doi.org/10.1353/bhm.2015.0076), [texte intégral](https://pmc.ncbi.nlm.nih.gov/articles/PMC4696514/). La formule de la figure 1 est une analogie de genre, pas un texte clair assuré du Voynich.

## Vérifications des 12 et 13 décembre

- [Photographies de Yale](https://collections.library.yale.edu/catalog/2002046), [détails et cadrages](../research/2026-12-12-unites-de-lecture/lectures/cartes/regions.csv) et [registre des 93 panneaux](../research/2026-12-12-unites-de-lecture/images/SOURCES.json).
- [AI-MUSE, E42 S.r.l.](https://ai-muse.eu/voynich/), [Tiltman](https://www.voynich.net/reeds/docs/tiltman.txt), [interlinéaire](https://voynich.nu/data/beta/LSI_ivtff_0d.txt). Les [empreintes et critères d’alignement](../research/2026-12-12-unites-de-lecture/lectures/METHODS.md) séparent observations manuelles, OCR et conversions de la même transcription.
- [*Lapidario* d’Alphonse X](https://www.cervantesvirtual.com/obra/lapidario--0/). Les [rangs vérifiés](../research/2026-12-12-unites-de-lecture/images/lapidaire/RAPPORT.md) concernent le texte édité. Le rapprochement avec les légendes a un [précédent en 2016](https://voynichattacks.wordpress.com/2016/10/13/alfonso-xs-lapidario-stones-stars-and-colours/).
- [Étalonnage des transpositions](../research/2026-12-12-unites-de-lecture/grille/etalonnage/checks.json) et [passages de Celse et d’Artusi](../research/2026-12-12-unites-de-lecture/grille/etalonnage/messages.csv).

## Conservation des gros fichiers

Les fichiers source volumineux restent dans les dossiers et archives de ressources déjà livrés séparément. Les inventaires présents dans ce dépôt donnent leurs noms, tailles, empreintes et provenance. Les liens temporaires signés de transfert, les identifiants d'authentification et les outils internes de transfert ne font pas partie du dépôt.
