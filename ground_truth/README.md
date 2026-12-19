# ground_truth/

Evaluation table for the Latin→Wolofal mapping, built from the annotation database (task T2: annotators verify or
correct a draft Wolofal translation).

| File | Content |
|---|---|
| `ground_truth.csv` | One row per annotator answer (1,083 answers on 538 units, 9 annotators). |
| `bleu_summary.csv` | Corpus-level BLEU for every subset × text preprocessing × system × tokenization. |
| `build_ground_truth.py` | Rebuilds both files from the two database exports (needs `sacrebleu`; run with `python3`, not `-I`). |

## Columns of `ground_truth.csv`
| Column | Meaning |
|---|---|
| `unit_id`, `source_corpus_id` | Unit id in the annotation tool and id of the sentence in the source corpus. |
| `annotator_id` | Pseudonymous annotator (ANN_xx). Units shared by several annotators appear once per annotator. |
| `is_shared_by_multiple_annotators` | True for the inter-annotator-agreement overlap units. |
| `wolof_latin` | The Wolof text (Latin script), input of the mapping. |
| `wolofal_draft` | The Wolofal draft shown to the annotator. |
| `annotator_marked_draft_correct` | The annotator's `translation_ok` answer. |
| `correction_status` | `confirmed_unchanged` or `corrected_by_annotator`. |
| `reference_is_wolofal_script` | False when the reference is mostly Latin letters (typed Wolof instead of Wolofal); such rows are excluded from the primary BLEU. |
| `wolofal_annotator_corrected` | **Reference.** The annotator's corrected Wolofal; when the draft was confirmed correct, a copy of `wolofal_draft`. |
| `wolofal_generated_by_mapping` | Wolofal generated from `wolof_latin` by `convert_document.py` (this repo's mapping). |
| `bleu_word_generated_vs_corrected` / `bleu_char_generated_vs_corrected` | Sentence BLEU (0–100, add-k smoothed) of the generated text against the reference, word-level (13a) and character-level. |
| `bleu_word_draft_vs_corrected` / `bleu_char_draft_vs_corrected` | Same for the draft, as a baseline (100 by construction when the draft was confirmed unchanged). |

BLEU is computed with sacrebleu 2.6 on text where only encoding variants of the same letter (ك→ک, ى/ی→ي) and invisible
format characters are normalised; diacritics are kept.

## Corpus BLEU of the mapping output (`wolofal_generated_by_mapping` vs `wolofal_annotator_corrected`)
Primary result: the 80 references typed in Latin script (`reference_is_wolofal_script` = False) are **excluded**.

| Subset (n) | Text preprocessing | Word BLEU | Char BLEU |
|---|---|---|---|
| all_annotations (1003) | raw_text | **9.74** | 49.13 |
| all_annotations (1003) | normalized_variants | **11.31** | 52.43 |
| all_annotations (1003) | normalized_no_diacritics | **39.85** | 62.27 |
| confirmed_unchanged (816) | raw_text | **10.95** | 54.42 |
| confirmed_unchanged (816) | normalized_variants | **12.47** | 57.55 |
| confirmed_unchanged (816) | normalized_no_diacritics | **46.14** | 71.18 |
| corrected_by_annotator (187) | raw_text | **4.39** | 25.06 |
| corrected_by_annotator (187) | normalized_variants | **6.19** | 29.28 |
| corrected_by_annotator (187) | normalized_no_diacritics | **11.46** | 25.26 |

For comparison, including those 80 rows (the earlier run): all annotations 10.64 word / 50.58 char BLEU
(normalized_variants). Excluding them changes the overall score only slightly, so they are not the main cause of the low
score. All numbers, incl. the draft baseline and both scopes, are in `bleu_summary.csv` (column `scope`).

Why it is low: the annotators' text follows another convention than the DPLN standard used by the mapping. In the
references c is written چ (418×) and p پ (214×) where the mapping writes ݖ and ݒ; vowels are often written with letters
(ې ۆ) and several variants of yeh/kaf/hamza occur; some Latin letters (ë, é, ñ) were left in the Wolofal text. Dropping
the diacritics lifts word BLEU a lot, so most of the gap is spelling convention, not wrong sounds. BLEU is precision-based
and gives no credit for a different but valid spelling.

## Data-quality warnings
- **80 of the 267 corrections are in Latin script, not Wolofal** (ANN_07_BIS 49, ANN_02_BIS 30, ANN_01 1): the annotator
  typed Wolof (Latin) in the correction field. They are flagged (`reference_is_wolofal_script`) and excluded from the primary BLEU; re-annotate
  them to get a complete reference.
- Reference spelling is not uniform (see above), and units shared by several annotators have several references.

## Viewer
`ground_truth_viewer.html` is a self-contained page (data and the Harmattan font embedded; works offline) to compare
Wolof, reference, generated text and draft side by side, with word-level differences highlighted, filters (status,
annotator, shared units), search, sort by BLEU, and an option to match words ignoring diacritics.
Rebuild with `python3 build_viewer.py` (uses `viewer_template.html`).

## Source
Supabase project `eknkdmesinkldvixqocz`, tables `abjad_t2_units` and `abjad_t2_answers`:
```sql
select json_agg(json_build_object('unit_id',unit_id,'is_common',is_common,'orig_id',data->>'orig_id',
       'wolof',data->>'draft_wolof_latin','draft',data->>'draft_wolofal_ajami') order by unit_id) from abjad_t2_units;
select json_agg(json_build_object('unit_id',unit_id,'annotator_id',ann_id,'translation_ok',translation_ok,
       'corrected',corrected_ajami) order by unit_id, ann_id) from abjad_t2_answers;
```
