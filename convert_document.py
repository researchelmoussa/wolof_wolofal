# -*- coding: utf-8 -*-
"""Convert a Latin-script Wolof text (e.g. a pdftotext dump) to Wolofal.

usage: python3 -I convert_document.py INPUT.txt OUTPUT_PREFIX
Writes OUTPUT_PREFIX.wolofal.txt, .csv (latin, wolofal, route), .html and .review.txt
Citation headers, page-number footers and '[Page n]' markers are handled (markers kept, header dropped).
"""
import csv, html, os, re, sys, unicodedata, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wolofal import latin_word_to_wolofal
from arabic_translit import arabic_word, is_arabic_token, MARKERS

SKIP = re.compile(r"^(Citation\s*:|http|\d+$)")
PAGE = re.compile(r"^\[(?:Page|Letter)\s*(\d+)[^\]]*\]$")   # [Page 3], [Page 2, Column 1], [Letter 4]
MARK = re.compile(r"^\[[^\]]{1,40}\]$")                         # any other short bracketed editorial marker

def strip_headers(text):
    """pdftotext output -> lines, with the per-page 'Citation: ... sites.bu.edu/...' header block removed."""
    out = []
    for page in text.split("\f"):
        lines = page.splitlines(); i = 0
        while i < len(lines):
            if re.match(r"\s*Citation\s*:", lines[i]):
                j = i
                while j < len(lines) and j < i + 6 and "sites.bu.edu" not in lines[j]: j += 1
                i = j + 1; continue
            out.append(lines[i]); i += 1
    return out
TOK = re.compile(r"([^\W\d_]+|[^\W_]*[\u02BE\u02BF][^\W_]*)", re.U)
PUNCT = {",": "،", ";": "؛", "?": "؟"}
ARTICLES = {"al", "l"}

def convert_line(line):
    """-> (wolofal, [arabic-routed tokens], [unhandled chars])"""
    parts = re.split(r"(\s+)", line.strip()); words = [p for p in parts if p and not p.isspace()]
    def word_tokens(w):  # split on hyphen, keep which hyphens follow an article
        return re.split(r"(-)", w)
    out, ar_tok, unk = [], [], []
    for p in parts:
        if not p or p.isspace():
            out.append(p); continue
        segs = word_tokens(p); res = []
        for j, s in enumerate(segs):
            if s == "-":
                prev = segs[j-1].lower() if j >= 1 else ""
                res.append("" if prev in ARTICLES else "-"); continue
            # peel punctuation
            m = re.match(r"^([^\w\u02BE\u02BF]*)(.*?)([^\w\u02BE\u02BF]*)$", s, re.U)
            pre, core, post = m.groups()
            if not core: res.append(s); continue
            as_ar = is_arabic_token(core)
            if as_ar: ar_tok.append(core)
            conv = arabic_word(core) if as_ar else latin_word_to_wolofal(core)
            res.append("".join(PUNCT.get(c, c) for c in pre) + conv + "".join(PUNCT.get(c, c) for c in post))
        out.append("".join(res))
    wol = "".join(out)
    for c in re.sub(r"[^\W\d_]", lambda m: m.group(0), wol):
        if c.isascii() and c.isalpha():    # Latin letter left over = not covered by the mapping
            unk.append(c)
    return wol, ar_tok, unk

def font_css():
    """Embed the bundled Harmattan font (fonts/*.woff, OFL) so the page works offline; fall back to Google Fonts."""
    import base64
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"); css = ""
    for fn, wt in (("Harmattan-Regular.woff", 400), ("Harmattan-Bold.woff", 700)):
        p = os.path.join(d, fn)
        if os.path.exists(p):
            b = base64.b64encode(open(p, "rb").read()).decode()
            css += f"@font-face{{font-family:'Harmattan';font-weight:{wt};src:url(data:font/woff;base64,{b}) format('woff')}}"
    return css or "@import url('https://fonts.googleapis.com/css2?family=Harmattan:wght@400;700&display=swap');"

def main(src, prefix):
    rows, page = [], 1
    stats = collections.Counter(); ar_all = collections.Counter(); unk_all = collections.Counter()
    for raw in strip_headers(open(src, encoding="utf-8").read()):
        s = raw.strip()
        if not s or SKIP.match(s): continue
        m = PAGE.match(s)
        if m: page = int(m.group(1)); rows.append((page, "page", s, s)); continue
        if MARK.match(s): rows.append((page, "page", s, s)); continue
        wol, ar, unk = convert_line(s)
        indent = len(raw) - len(raw.lstrip()) >= 8
        rows.append((page, "b" if indent else "a", s, wol))
        stats["lines"] += 1; stats["arabic_tokens"] += len(ar)
        ar_all.update(t.lower() for t in ar); unk_all.update(unk)
    base = prefix
    with open(base + ".wolofal.txt", "w", encoding="utf-8") as f:
        for pg, k, lat, wol in rows:
            f.write(("\n" + wol + "\n") if k == "page" else (("    " if k == "b" else "") + wol + "\n"))
    with open(base + ".csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["page", "hemistich", "latin", "wolofal"]); w.writerows(rows)
    with open(base + ".html", "w", encoding="utf-8") as f:
        f.write('<!doctype html><meta charset="utf-8"><title>Wolofal</title><style>' + font_css() +
                'body{max-width:60em;margin:2em auto;font-family:sans-serif}'
                '.p{color:#888;text-align:center;margin:1.5em 0}.r{display:flex;justify-content:space-between;gap:2em;border-bottom:1px solid #eee;padding:.3em 0}'
                '.l{direction:ltr;font:14px/1.5 sans-serif;color:#555;flex:1}'
                '.w{direction:rtl;font-family:"Harmattan","Scheherazade New","Noto Naskh Arabic",serif;font-size:30px;line-height:1.9;flex:1;text-align:right}</style>\n')
        for pg, k, lat, wol in rows:
            f.write(f'<div class="p">{html.escape(lat)}</div>\n' if k == "page" else
                    f'<div class="r"><div class="l">{html.escape(lat)}</div><div class="w" lang="wo-Arab">{html.escape(wol)}</div></div>\n')
    with open(base + ".review.txt", "w", encoding="utf-8") as f:
        f.write(f"lines converted: {stats['lines']}\ntokens routed through the Arabic-transliteration path: {stats['arabic_tokens']}\n")
        f.write("unhandled characters: " + (", ".join(f"{c}×{n}" for c, n in unk_all.items()) or "none") + "\n\nArabic-path tokens (check these):\n")
        f.write("\n".join(f"{t}\t{n}" for t, n in sorted(ar_all.items())))
    print(dict(stats), "unhandled:", dict(unk_all))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
