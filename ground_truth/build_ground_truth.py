# -*- coding: utf-8 -*-
"""Build ground_truth/ground_truth.csv and bleu_summary.csv from the annotation database export.

usage: python3 -I build_ground_truth.py UNITS.json ANSWERS.json OUT_DIR
UNITS.json   [{unit_id,is_common,orig_id,wolof,draft}]            (abjad_t2_units)
ANSWERS.json [{unit_id,annotator_id,translation_ok,corrected}]    (abjad_t2_answers)
See README.md for the SQL that produces them.
"""
import csv, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sacrebleu.metrics import BLEU
from convert_document import convert_line

# --- scoring-time normalisation: only encoding variants of the same letter + invisible format characters ---
VARIANTS = str.maketrans({"ك": "ک", "ى": "ي", "ی": "ي", "\u0640": None, "\u200c": None, "\u200d": None, "\u200e": None, "\u200f": None})
def normalize(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).translate(VARIANTS)).strip()
def latin_share(s):
    """share of Latin letters among Latin + Arabic-script letters (a 'correction' typed in Latin script is not Wolofal)"""
    lat = sum(1 for c in s if c.isalpha() and ord(c) < 0x250)
    ara = sum(1 for c in s if "\u0600" <= c <= "\u08FF")
    return lat / (lat + ara) if lat + ara else 0.0

def strip_marks(s):
    return re.sub(r"\s+", " ", "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")).strip()

BLEU_WORD = BLEU(tokenize="13a", effective_order=True)       # sentence-level, add-k smoothed
BLEU_CHAR = BLEU(tokenize="char", effective_order=True)
def sent(metric, hyp, ref): return round(metric.sentence_score(hyp, [ref]).score, 2)

def main(units_f, answers_f, out):
    units = {u["unit_id"]: u for u in json.load(open(units_f, encoding="utf-8"))}
    answers = json.load(open(answers_f, encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    rows = []
    gen_cache = {}
    for a in sorted(answers, key=lambda a: (a["unit_id"], a["annotator_id"])):
        u = units[a["unit_id"]]
        if u["unit_id"] not in gen_cache:
            gen_cache[u["unit_id"]] = convert_line(u["wolof"])[0]
        corrected = (a["corrected"] or "").strip()
        ref = corrected if (a["translation_ok"] is False and corrected) else u["draft"]
        gen = gen_cache[u["unit_id"]]
        n_ref, n_gen, n_draft = normalize(ref), normalize(gen), normalize(u["draft"])
        rows.append({
            "unit_id": u["unit_id"],
            "source_corpus_id": u["orig_id"],
            "annotator_id": a["annotator_id"],
            "is_shared_by_multiple_annotators": u["is_common"],
            "wolof_latin": u["wolof"],
            "wolofal_draft": u["draft"],
            "annotator_marked_draft_correct": a["translation_ok"],
            "correction_status": "corrected_by_annotator" if ref != u["draft"] else "confirmed_unchanged",
            "wolofal_annotator_corrected": ref,
            "reference_is_wolofal_script": latin_share(ref) <= 0.3,
            "wolofal_generated_by_mapping": gen,
            "bleu_word_generated_vs_corrected": sent(BLEU_WORD, n_gen, n_ref),
            "bleu_char_generated_vs_corrected": sent(BLEU_CHAR, n_gen, n_ref),
            "bleu_word_draft_vs_corrected": sent(BLEU_WORD, n_draft, n_ref),
            "bleu_char_draft_vs_corrected": sent(BLEU_CHAR, n_draft, n_ref),
        })
    with open(os.path.join(out, "ground_truth.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # corpus-level BLEU
    summary = []
    scopes = {"excluding_latin_script_references": [r for r in rows if r["reference_is_wolofal_script"]],
              "including_all_rows": rows}
    prep = {"raw_text": lambda s: s, "normalized_variants": normalize,
            "normalized_no_diacritics": lambda s: strip_marks(normalize(s))}
    for scope, srows in scopes.items():
      subsets = {"all_annotations": srows,
                 "confirmed_unchanged": [r for r in srows if r["correction_status"] == "confirmed_unchanged"],
                 "corrected_by_annotator": [r for r in srows if r["correction_status"] == "corrected_by_annotator"]}
      for sub, rs in subsets.items():
        for pname, fn in prep.items():
            for sysname, col in (("generated_by_mapping", "wolofal_generated_by_mapping"), ("draft", "wolofal_draft")):
                refs = [fn(r["wolofal_annotator_corrected"]) for r in rs]
                hyps = [fn(r[col]) for r in rs]
                for tok in ("13a", "char"):
                    s = BLEU(tokenize=tok).corpus_score(hyps, [refs])
                    summary.append({"scope": scope, "subset": sub, "text_preprocessing": pname, "system": sysname,
                                    "tokenization": "word" if tok == "13a" else "character",
                                    "n_sentences": len(rs), "corpus_bleu": round(s.score, 2),
                                    "precisions_1_to_4": "/".join(f"{p:.1f}" for p in s.precisions),
                                    "brevity_penalty": round(s.bp, 3), "length_ratio": round(s.ratio, 3)})
    with open(os.path.join(out, "bleu_summary.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    print(len(rows), "rows written")
    for s in summary:
        if s["scope"].startswith("excluding") and s["subset"] == "all_annotations" and s["text_preprocessing"] == "normalized_variants":
            print(s)

if __name__ == "__main__":
    main(*sys.argv[1:4])
