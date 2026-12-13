# Checking an uncertain initial against a line reader and masked crops

If you intend to read the crops, open [the response sheet](ESSAI.md) before reading the results or the keys. The French [report](RAPPORT.md) contains the observations. This study tests the reliability of a graphic distinction. It assigns no sound or meaning to a sign.

## Provenance

- Photographs come from the Beinecke Rare Book and Manuscript Library, Yale University, [MS 408](https://collections.library.yale.edu/catalog/2002046). [Region URLs, SHA-256 and crop checks](cartes/regions.csv) refer to the returned JPEGs. The public sheet references Yale directly. The offline version embeds the same 34 JPEGs locally.
- [AI-MUSE, E42 S.r.l.](https://ai-muse.eu/voynich/) provides the [line predictions](https://ai-muse.eu/data/voynich/ai-muse-voynich-lines.jsonl). The exact file used has SHA-256 `d95c265a224b0215c7f24c04ea55f90f3364ce557c1caae23d1f669b8c9b48b9`. We use the supplied predictions, never refitting the recognizer. The output tables contain derived comparisons. Obtain the source file separately. The recognizer learned from ZL, even when a given page was held out.
- [Tiltman’s transcription](https://www.voynich.net/reeds/docs/tiltman.txt), line 112, SHA-256 `a5307a0437d06fdb46ca2295248312b4fde092d19d44c4a2953bce3d21db5b24`. Its [interlinear rendering](https://voynich.nu/data/beta/LSI_ivtff_0d.txt), line 35015, SHA-256 `3f3f2af18cde10efe75c582f49b07b651c3397022fcbfa5854fecc424c121afa`, represents the same testimony. These two checks were manual.
- The scripts verify input digests for the project register and the contour-based results of steps 68–70. The focal disagreement, other specific examples and the training transcription were known before the [control protocol](PLAN.md). The references in this sample are fallible.

## Alignment

Use location-matched single-locus paragraph lines with a page-held-out fold. Reconstruct ZL ranks after splitting weak boundaries. Align the full word sequences with unit insertion and deletion costs. Identical strings and switches between initial `o` and `a` before the same nonempty suffix cost zero. Other replacements cost one. Accept a position only if all optimal paths give the same machine index with the required suffix and initial. The program checks its alignment logic against brute force on 1,600 tiny examples. [Counts and hashes](mesures/audit.json) document exclusions. The 1,204 comparable positions out of 1,820 are selected for agreement on the remaining letters. Accuracy within that subset does not estimate overall OCR accuracy.

## Masked readings

The [rule](LECTEURS.md) and [randomized orders](cartes/) were set before the two internal AI readers gave their answers. There are 22 controls and 12 probes. The matched controls span eight pages with both initials in the same context, with two examples per page. Six additional controls come from the focal page. An early count missed one matched pair. The final exercise has 34 windows. Readers B and D received separate orders without locus names. The series V is intended for external readers. Anyone opening the key or results can compromise masking.

Score the descending extension on the right (D) separately from closure (F) and optional free transcription (G). Count uncertainty and poor framing against control success. The required counts per reader are 7/8 for each matched initial and 5/6 on the focal page. For an internal call on a probe, both readers must pass the controls, agree on D and report no recognition. This describes a feature. The two AI readers may share biases. Human assessment is still absent.

## Reproduction

Use the [study environment](../REPRODUCTION.md) from its root with assertions enabled. Set `OCR` to the unmodified JSONL download. Use a new output directory for each command.

```sh
tmp=$(mktemp -d)
python3 -B lectures/alignment.py --ocr "$OCR" --out "$tmp/ocr"
python3 -B lectures/cards.py --series B D V --out "$tmp/orders"
python3 -B lectures/score.py --out "$tmp/internal"
python3 -B lectures/workshop.py --out "$tmp/public"
diff -rq lectures/mesures "$tmp/ocr"
diff -rq lectures/avis "$tmp/internal"
for k in B D V ; do cmp "lectures/cartes/$k.csv" "$tmp/orders/$k.csv" ; done
for k in atelier.html ESSAI.md answers.csv ; do cmp "lectures/$k" "$tmp/public/$k" ; done
```

To check crops, save each URL from `cartes/regions.csv` as `ficheV01.jpg` through `ficheV34.jpg` in `REGIONS`. Use `SCANS` for the additional directory of full-size images from the [image registry](../images/SOURCES.json). The form test needs Playwright for Python and Google Chrome.

```sh
python3 -B lectures/workshop.py --images "$REGIONS" --verify "$VOYNICH_MORE" "$VOYNICH_REFS" "$SCANS" --out "$tmp/regions.csv"
cmp lectures/cartes/regions.csv "$tmp/regions.csv"
python3 -B lectures/workshop.py --images "$REGIONS" --out "$tmp/offline.html"
python3 -B lectures/check_form.py --images "$REGIONS" --online "$tmp/public/atelier.html" --offline "$tmp/offline.html"
```

The browser check ran at widths 375, 740 and 1180 for the offline version and 360 for the public version. It served the previously fetched JPEGs for matching Yale URLs in the online test, with no live requests from Chrome. It exercises both languages, zoom, partial export, input validation, resume and complete export. The public sheet has no answer submission service. To score an exported JSON locally, run `python3 -B lectures/score.py --submitted "$ANSWERS" --out "$tmp/external"`. Keep any reader’s raw export private unless they agree to release it. A single returned sheet cannot establish independent consensus.
