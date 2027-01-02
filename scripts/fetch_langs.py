#!/usr/bin/env python3
"""Lädt je Benchmark das schnellste gelistete Programm der gewünschten Sprachen
(Standard: alle unten aufgeführten) von den Performance-Seiten des Benchmarks Game herunter.

Aufruf: fetch_langs.py [ZIELORDNER] [sprachordner ...]   (z. B. python javascript)"""
import html
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://benchmarksgame-team.pages.debian.net/benchmarksgame"
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "sources"
LANGS = {"gpp": ("cpp", "cpp", "C++ g++"), "go": ("go", "go", "Go"), "csharpaot": ("csharp", "cs", "C# naot"),
         "python3": ("python", "py", "Python 3"), "node": ("javascript", "js", "Node.js")}
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
if len(sys.argv) > 2:
    wanted = set(sys.argv[2:])
    LANGS = {k: v for k, v in LANGS.items() if v[0] in wanted}
    if not LANGS:
        raise SystemExit(f"unbekannte Sprachordner: {sorted(wanted)}")


def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(2)


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


chosen = {}
for b in BENCH:
    page = get(f"{BASE}/performance/{b}.html")
    # Liste ist nach Laufzeit sortiert; das erste Programm je Sprache ist das schnellste.
    rows = re.findall(r'<a href="\.\./program/([^"]+)\.html"><span>(.*?)</span></a>', page, re.S)
    for tag, (folder, ext, label) in LANGS.items():
        for urlname, text in rows:
            if re.fullmatch(rf"{b}-{tag}-\d+", urlname):
                chosen[(b, folder)] = (urlname, strip(text).replace("\xa0", " "))
                break

for (b, folder), (urlname, label) in chosen.items():
    ext = LANGS[[k for k in LANGS if urlname.startswith(b + "-" + k + "-")][0]][1]
    page = get(f"{BASE}/program/{urlname}.html")
    title = strip(re.search(r"<h1>(.*?)</h1>", page, re.S).group(1)).replace("\xa0", " ")
    pres = re.findall(r"<pre>(.*?)</pre>", page, re.S)
    assert len(pres) == 2, (urlname, len(pres))
    source = strip(pres[0])
    log = strip(pres[1])
    out = ROOT / folder
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{b}.{ext}").write_text(source, encoding="utf-8")
    (out / f"{b}.notes.txt").write_text(f"# {title}\n# URL: {BASE}/program/{urlname}.html\n\n\n{log}", encoding="utf-8")
    make = re.search(r"MAKE:\n(.*?)\n\n", log, re.S)
    print(f"{folder:6} {urlname:28} {len(source):6} B  {label:14} {make.group(1).splitlines()[0][:110] if make else '?'}")
print(len(chosen), "Dateien")
