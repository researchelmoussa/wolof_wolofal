# -*- coding: utf-8 -*-
"""Build ground_truth_viewer.html: a self-contained page (data + Harmattan font embedded) to compare
the Wolofal texts of ground_truth.csv.   usage: python3 build_viewer.py"""
import base64, csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "ground_truth.csv"), encoding="utf-8-sig")))
summ = list(csv.DictReader(open(os.path.join(HERE, "bleu_summary.csv"), encoding="utf-8")))
keys = {"u": "unit_id", "a": "annotator_id", "sh": "is_shared_by_multiple_annotators", "l": "wolof_latin",
        "d": "wolofal_draft", "ok": "annotator_marked_draft_correct", "st": "correction_status",
        "r": "wolofal_annotator_corrected", "rs": "reference_is_wolofal_script", "g": "wolofal_generated_by_mapping",
        "bw": "bleu_word_generated_vs_corrected", "bc": "bleu_char_generated_vs_corrected"}
data = [{k: r[v] for k, v in keys.items()} for r in rows]
for r in data:
    r["bw"] = float(r["bw"]); r["bc"] = float(r["bc"]); r["sh"] = r["sh"] == "True"; r["rs"] = r["rs"] == "True"
S = [s for s in summ if s["scope"] == "excluding_latin_script_references" and s["system"] == "generated_by_mapping" and s["text_preprocessing"] in ("raw_text", "normalized_variants", "normalized_no_diacritics")]
def font(fn, w):
    b = base64.b64encode(open(os.path.join(HERE, "..", "fonts", fn), "rb").read()).decode()
    return f"@font-face{{font-family:'Harmattan';font-weight:{w};src:url(data:font/woff;base64,{b}) format('woff')}}"
tpl = open(os.path.join(HERE, "viewer_template.html"), encoding="utf-8").read()
html = (tpl.replace("/*FONTS*/", font("Harmattan-Regular.woff", 400) + font("Harmattan-Bold.woff", 700))
           .replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
           .replace("/*SUMMARY*/", json.dumps(S, ensure_ascii=False)))
open(os.path.join(HERE, "ground_truth_viewer.html"), "w", encoding="utf-8").write(html)
print("written", len(html) // 1024, "KB,", len(data), "rows")
