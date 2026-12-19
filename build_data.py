# -*- coding: utf-8 -*-
"""Build data/<manuscript>/ for every Wolof manuscript of the BU NEH Ajami project.

usage: python3 -I build_data.py [--no-convert] [slug ...]
For each manuscript it saves
  ground_truth_<N>ppi.pdf   smallest ("reduced") manuscript PDF available
  transcription.pdf / .txt  the Latin-script transcription (text via pdftotext)
  transcription.wolofal.*   Wolofal generated with the mapping (convert_document.py)
  metadata.json             title, page, source URLs (incl. English/French translations, not downloaded)
Source: https://sites.bu.edu/nehajami/the-four-languages/wolof/wolof-manuscripts/
Citation: Fallou Ngom (PI), Elhadji Djibril Diagne, Cheikh Mouhamadou S. Diop, Daivi Rodima-Taylor,
Martin Aucoin, and other contributors. 2022. NEH Ajami project, Boston University.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = "https://sites.bu.edu"
INDEX = BASE + "/nehajami/the-four-languages/wolof/wolof-manuscripts/"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def get(url, ref=INDEX, tries=6):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": ref})
            return urllib.request.urlopen(req, timeout=180).read()
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise RuntimeError(f"{url}: {err}")

def q(path): return BASE + urllib.parse.quote(path)

def manuscripts():
    idx = get(INDEX).decode("utf-8", "ignore")
    pages = sorted(set(re.findall(r'href="(' + re.escape(INDEX) + r'[^/"]+/)"', idx)))
    for p in pages:
        h = get(p).decode("utf-8", "ignore")
        pdfs = sorted(set(re.findall(r'href="([^"]+\.pdf)"', h)))
        title = re.sub(r"\s*\|\s*NEH Ajami.*", "", re.search(r"<title>(.*?)</title>", h, re.S).group(1)).strip()
        ppi = [x for x in pdfs if re.search(r"_\d+ppi\.pdf$", x)]
        gt = min(ppi, key=lambda x: int(re.search(r"_(\d+)ppi", x).group(1))) if ppi else None
        tr = next((x for x in pdfs if x.endswith("_Transcription.pdf")), None)
        yield dict(slug=p.rstrip("/").split("/")[-1], title=title, page=p, ground_truth=gt, transcription=tr,
                   translations={k: x for x in pdfs for k in ("English", "French") if f"_{k}-translation" in x},
                   other_images=[x for x in ppi if x != gt])

def main(argv):
    convert = "--no-convert" not in argv
    only = [a for a in argv if not a.startswith("--")]
    from convert_document import main as convert_text
    os.makedirs(DATA, exist_ok=True)
    for m in manuscripts():
        if only and m["slug"] not in only: continue
        d = os.path.join(DATA, m["slug"]); os.makedirs(d, exist_ok=True)
        files = {}
        if m["ground_truth"]:
            ppi = re.search(r"_(\d+)ppi", m["ground_truth"]).group(1)
            files["ground_truth"] = f"ground_truth_{ppi}ppi.pdf"
        if m["transcription"]: files["transcription"] = "transcription.pdf"
        for key, fn in files.items():
            out = os.path.join(d, fn)
            if not os.path.exists(out):
                m_ref = m["page"]
                open(out, "wb").write(get(q(m[key]), ref=m_ref)); print("downloaded", m["slug"], fn, os.path.getsize(out))
        txt = os.path.join(d, "transcription.txt")
        if m["transcription"]:
            subprocess.run(["pdftotext", "-layout", os.path.join(d, "transcription.pdf"), txt], check=True)
            if convert: convert_text(txt, os.path.join(d, "transcription"))
        json.dump({**m, "files": files, "source": INDEX,
                   "citation": "Fallou Ngom (PI), Elhadji Djibril Diagne, Cheikh Mouhamadou S. Diop, Daivi Rodima-Taylor, Martin Aucoin, and other contributors. NEH Ajami project, Boston University."},
                  open(os.path.join(d, "metadata.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main(sys.argv[1:])
