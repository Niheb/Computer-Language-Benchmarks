#!/usr/bin/env python3
"""Zaehlt LLM-Ausgabe-Tokens der Benchmark-Quelltexte je Variante.

Verwendet den Tokenizer tiktoken (Encoding o200k_base) als standardisierten Proxy fuer
die Tokens, die ein LLM beim Erzeugen der Programme ausgeben muesste. Gezaehlt wird
der komplette Quelltext der jeweiligen Programmdatei je Benchmark (inkl. Kommentare
und Leerzeilen); gemeinsame Hilfsdateien und Build-Wrapper bleiben wie bei den
Codezeilen unberuecksichtigt.

Voraussetzung: pip install tiktoken
Ausgabe: output_tokens.json
"""
import json
from pathlib import Path

try:
    import tiktoken
except ImportError as exc:
    raise SystemExit("tiktoken fehlt – bitte installieren: pip install tiktoken") from exc

import code_lines

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER = "o200k_base"


def main():
    enc = tiktoken.get_encoding(TOKENIZER)
    variants = code_lines.VARIANTS + ["blood_orig"]
    data = {}
    for v in variants:
        per = {}
        for b in code_lines.BENCH:
            p = code_lines.source_file(v, b)
            text = p.read_text(encoding="utf-8", errors="replace")
            per[b] = len(enc.encode(text, disallowed_special=()))
        data[v] = {"total": sum(per.values()), "benchmarks": per}
    out = {
        "tokenizer": f"tiktoken {TOKENIZER}",
        "note": "LLM-Ausgabe-Tokens als Tokenisierung der jeweiligen Programmquelle je Benchmark "
                "(inkl. Kommentare/Leerzeilen); gemeinsame Hilfsdateien und Build-Wrapper nicht gezaehlt.",
        "benchmarks": code_lines.BENCH,
        "variants": data,
    }
    (ROOT / "data" / "output_tokens.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for v in variants:
        print(f"{v:15s} {data[v]['total']:6d} Tokens")


if __name__ == "__main__":
    main()
