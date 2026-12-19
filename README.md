# Wolof (Latin) ⇄ Wolofal mapping

- `mapping.csv` / `mapping.json` – the table (consonants, vowels, long vowels, prenasalized, markers).
- `mapping.py` – the same data as Python dicts. `wolofal.py` – rule-based converters. `test_wolofal.py` – tests.

Source: DPLN 1990 standard (G. Currah, *Orthographe Wolofal*, 2015) as reproduced on Wikipedia.
www.omniglot.com could not be fetched (Cloudflare bot check) – cross-check against Omniglot's chart.

Known limits: sukun placement and shadda on prenasalized clusters are inconsistent in the source
tables; vowel-initial long vowels other than aa, loan-letter values, and obsolete diacritic variants
(U+065C/065D) are not disambiguated. Not validated on real manuscripts.

```
python3 -I test_wolofal.py
```

## Data

`data/` holds the BU NEH Ajami Wolof manuscripts (ground-truth PDFs, transcriptions, generated Wolofal); see `data/README.md`. Rebuild with `python3 -I build_data.py`.

## Converting a whole text

```
python3 -I convert_document.py INPUT.txt OUTPUT_PREFIX
```
Writes `OUTPUT_PREFIX.wolofal.txt`, `.csv` (page, hemistich, latin, wolofal), `.html` (side by side, RTL) and
`.review.txt` (tokens routed through the Arabic path + unhandled characters).

- `convert_document.py` – reads a Latin Wolof text, drops citation/page-number lines, keeps `[Page n]` markers.
- `arabic_translit.py` – words with ā ī ū ḥ ṣ ḍ ṭ ẓ ʿ ʾ, kh sh dh th gh or z are Arabic loans and go through
  this path (tanwin is written as vowel + nūn; no sun-letter assimilation). Check them in `.review.txt`.

The HTML embeds the bundled Harmattan font (`fonts/`, SIL OFL) so the Wolofal letters and vowel marks (U+08F4–08FA) display offline.
