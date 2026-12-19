# -*- coding: utf-8 -*-
"""Scholarly Arabic transliteration (ā ī ū ḥ ṣ ḍ ṭ ẓ ʿ ʾ, kh sh dh th gh) -> vocalised Arabic script.
Used for Arabic quotations inside Wolof texts. Falls back to the Wolof letters/vowels for
anything else (c, p, g, ñ, ŋ, à, ë, é, o, ó) so that mixed words such as 'Mbàkkī' still convert.
Not a full Arabic orthography engine: no sun-letter assimilation, no hamzat al-wasl rules, tanwin is
written as vowel+nūn."""
import unicodedata
from mapping import SHORT_VOWELS, CONSONANTS, SUKUN, SHADDA
NASAL_OK = {("m", "b"), ("m", "p"), ("n", "c"), ("n", "d"), ("n", "j"), ("n", "q"), ("n", "k"), ("n", "g")}

AR_CONS = {"th": "ث", "dh": "ذ", "kh": "خ", "sh": "ش", "gh": "غ",
           "ṯ": "ث", "ḏ": "ذ", "ġ": "غ", "š": "ش", "ǧ": "ج",
           "ḥ": "ح", "ṣ": "ص", "ḍ": "ض", "ṭ": "ط", "ẓ": "ظ",
           "ʿ": "ع", "ʻ": "ع", "ʾ": "ء", "ʼ": "ء",
           "b": "ب", "t": "ت", "j": "ج", "d": "د", "r": "ر", "z": "ز", "s": "س",
           "f": "ف", "q": "ق", "k": "ک", "l": "ل", "m": "م", "n": "ن", "h": "ه",
           "w": "و", "y": "ي", "x": "خ", "c": "ݖ", "p": "ݒ", "g": "گ", "ñ": "ݧ", "ŋ": "ݝ"}
SHORT = {"a": "\u064E", "i": "\u0650", "u": "\u064F"}
SHORT.update({k: v[0] for k, v in SHORT_VOWELS.items() if k not in SHORT})
LONG = {"ā": ("\u064E", "ا"), "ī": ("\u0650", "ي"), "ū": ("\u064F", "و")}
from mapping import LONG_VOWELS          # Wolof long vowels (aa ee ée ii oo óo uu ëe) also occur in loanwords
LONG.update({k: (d, c) for k, (d, c, _) in LONG_VOWELS.items()})
MARKERS = set("āīūḥṣḍṭẓʿʾʻʼṯḏġšǧ")
DIGRAPHS = ("th", "dh", "kh", "sh", "gh")

def is_arabic_token(tok):
    t = unicodedata.normalize("NFC", tok.lower())
    return any(c in MARKERS for c in t) or any(d in t for d in DIGRAPHS) or "z" in t   # z, v: not Wolof phonemes

def _tok(w):
    out, i = [], 0
    while i < len(w):
        ch = w[i]
        if w[i:i+2] in DIGRAPHS:
            out.append(("C", w[i:i+2], False)); i += 2
        elif w[i:i+2] in LONG:
            out.append(("V", w[i:i+2], True)); i += 2
        elif ch in LONG:
            out.append(("V", ch, True)); i += 1
        elif ch in SHORT:
            out.append(("V", ch, False)); i += 1
        elif ch in AR_CONS:
            if w[i+1:i+2] == ch and ch not in "ʿʾ":
                out.append(("C", ch, True)); i += 2
            else:
                out.append(("C", ch, False)); i += 1
        else:
            out.append(("X", ch, False)); i += 1
    return out

def arabic_word(word):
    w = unicodedata.normalize("NFC", word.lower()); t = _tok(w); out = []
    for i, (k, v, f) in enumerate(t):
        nxt = t[i+1] if i + 1 < len(t) else None
        if k == "X":
            out.append(v); continue
        if k == "V":
            if i == 0 or t[i-1][0] != "C":          # vowel-initial: alif carrier
                if f and v in ("ā", "aa"): out.append("آ")
                elif f: out.append("ا" + LONG[v][0] + LONG[v][1] + (LONG[v][0] if LONG[v][1] == "ع" else ""))
                else: out.append("ا" + SHORT[v])
            continue
        letter = AR_CONS[v]; mark = ""; tail = ""
        if nxt and nxt[0] == "V":
            if nxt[2]:
                mark = LONG[nxt[1]][0]; tail = LONG[nxt[1]][1] + (mark if LONG[nxt[1]][1] == "ع" else "")
            else:
                mark = SHORT[nxt[1]]
            out.append(letter + mark + (SHADDA if f else "") + tail)
        else:
            nasal = nxt and nxt[0] == "C" and (v, nxt[1]) in NASAL_OK
            out.append(letter + (SHADDA if f else ("" if nasal else SUKUN)))
    return "".join(out)
