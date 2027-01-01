#!/usr/bin/env python3
"""LLM-Generierungsbenchmark (Ollama): Modell erzeugt Loesungen je Sprache/Benchmark.

Misst Ausgabe-Tokens (eval_count), Generierungsdauer, Compile-/Laufzeit und prueft die
Ausgabe per SHA-256 gegen die Referenz. Standardmaessig wird nur der Status geschrieben
(--status-only); mit --run wird das konfigurierte Modell tatsaechlich befragt.

Beispiel:
  python3 run_llm_benchmark.py --run --model qwen3.8:27b --benchmarks fannkuchredux --languages c,python,javascript --trials 1
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "llm_results.json"
BENCH = ["binarytrees", "fannkuchredux", "fasta", "knucleotide", "mandelbrot",
         "nbody", "pidigits", "regexredux", "revcomp", "spectralnorm"]
DESCRIPTIONS = {
    "binarytrees": "Allocate, traverse and check binary trees for depths 4..N following the Benchmarks Game binarytrees task.",
    "fannkuchredux": "Compute the maximum pancake-flip count (fannkuch) and checksum for permutations of size N following the Benchmarks Game fannkuchredux task.",
    "fasta": "Generate the Benchmarks Game fasta output of size N using the specified LCG and probability tables.",
    "knucleotide": "Read a FASTA sequence from stdin and output the Benchmarks Game k-nucleotide frequency tables and query answers.",
    "mandelbrot": "Render the Benchmarks Game mandelbrot PBM bitmap of size N to stdout.",
    "nbody": "Simulate the Benchmarks Game n-body solar system for N steps and print the final energy.",
    "pidigits": "Compute N decimal digits of pi following the Benchmarks Game pidigits output format.",
    "regexredux": "Read FASTA from stdin and perform the Benchmarks Game regex-redux reductions and counts.",
    "revcomp": "Read FASTA from stdin and output its reverse complement following the Benchmarks Game format.",
    "spectralnorm": "Compute the Benchmarks Game spectral-norm eigenvalue approximation for N.",
}
LANGUAGES = ["c", "cpp", "rust", "go", "csharp", "blood", "goose", "python", "javascript"]
EXT = {"c": "c", "cpp": "cpp", "rust": "rs", "go": "go", "csharp": "cs", "blood": "blood",
       "goose": "goose", "python": "py", "javascript": "js"}


def ollama_generate(host, model, prompt, timeout=300):
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False,
                          "options": {"temperature": 0}}).encode()
    req = urllib.request.Request(host.rstrip("/") + "/api/generate", data=payload,
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode())
    return data, time.perf_counter() - t0


def extract_code(text):
    if "```" not in text:
        return text.strip()
    parts = text.split("```")
    best = ""
    for i in range(1, len(parts), 2):
        block = parts[i]
        if "\n" in block:
            block = block.split("\n", 1)[1]
        if len(block) > len(best):
            best = block
    return best.strip()


def adapter(lang, src, workdir):
    if lang == "python":
        return ["python3", "-OO", str(src)], workdir
    if lang == "javascript":
        return ["node", str(src)], workdir
    if lang == "c":
        exe = workdir / "prog"
        p = subprocess.run(["gcc", "-O3", "-o", str(exe), str(src), "-lm", "-pthread", "-fopenmp"],
                           cwd=workdir, capture_output=True, text=True)
        return (([str(exe)], workdir) if p.returncode == 0 else (None, p.stderr[-500:]))
    if lang == "cpp":
        exe = workdir / "prog"
        p = subprocess.run(["g++", "-O3", "-std=c++17", "-o", str(exe), str(src), "-lm", "-pthread", "-fopenmp"],
                           cwd=workdir, capture_output=True, text=True)
        return (([str(exe)], workdir) if p.returncode == 0 else (None, p.stderr[-500:]))
    if lang == "rust":
        exe = workdir / "prog"
        p = subprocess.run(["rustc", "-O", "-o", str(exe), str(src)], cwd=workdir, capture_output=True, text=True)
        return (([str(exe)], workdir) if p.returncode == 0 else (None, p.stderr[-500:]))
    if lang == "go":
        exe = workdir / "prog"
        p = subprocess.run(["go", "build", "-o", str(exe), str(src)], cwd=workdir, capture_output=True, text=True)
        return (([str(exe)], workdir) if p.returncode == 0 else (None, p.stderr[-500:]))
    if lang == "goose":
        exe = workdir / "prog"
        p = subprocess.run(["goose", "build", str(src), "-o", str(exe), "--cc", "gcc"],
                           cwd=workdir, capture_output=True, text=True)
        return (([str(exe)], workdir) if p.returncode == 0 else (None, p.stderr[-500:]))
    if lang == "csharp":
        proj = workdir / "proj"
        proj.mkdir(exist_ok=True)
        shutil.copy2(src, proj / "Program.cs")
        (proj / "prog.csproj").write_text(
            "<Project Sdk=\"Microsoft.NET.Sdk\"><PropertyGroup><OutputType>Exe</OutputType>"
            "<TargetFramework>net11.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>"
            "<AllowUnsafeBlocks>true</AllowUnsafeBlocks></PropertyGroup></Project>\n")
        exe = workdir / "prog"
        p = subprocess.run(["/usr/bin/dotnet", "publish", "-c", "Release", "-o", "out"],
                           cwd=proj, capture_output=True, text=True)
        if p.returncode != 0:
            return None, p.stderr[-500:]
        shutil.copy2(proj / "out" / "prog", exe)
        return [str(exe)], workdir
    if lang == "blood":
        # Minimales Blood-Paket um die einzelne Datei bauen zu koennen.
        pkg = workdir / "pkg"
        pkg.mkdir(exist_ok=True)
        (pkg / "package.blood").write_text("Package { name: \"llm_probe\" entry: \"llm_probe.main\" }\n")
        shutil.copy2(src, pkg / "main.blood")
        text = (pkg / "main.blood").read_text(encoding="utf-8", errors="replace")
        if "namespace llm_probe" not in text:
            text = "namespace llm_probe\n" + text
            (pkg / "main.blood").write_text(text, encoding="utf-8")
        p = subprocess.run(["blood", "build", "llm_probe.main", "--release", "--opt", "3"],
                           cwd=pkg, capture_output=True, text=True)
        if p.returncode != 0:
            return None, p.stderr[-500:]
        return [str(pkg / "llm_probe")], workdir
    return None, "unbekannte Sprache"


def run_one(host, model, bench, lang, meta, ref_hash, timeout):
    prompt = (
        f"Write a complete, self-contained {lang} program that implements this Computer Language Benchmarks Game task:\n"
        f"{DESCRIPTIONS.get(bench, bench)}\n\n"
        f"The program is invoked with arguments {meta.get('args')} and stdin {meta.get('stdin')} as in the benchmark.\n"
        f"Output exactly the same text format as the official Benchmarks Game reference, then print nothing else.\n"
        f"Return only the source code in a single code block."
    )
    try:
        resp, gen_s = ollama_generate(host, model, prompt, timeout=timeout)
    except Exception as exc:
        return {"benchmark": bench, "language": lang, "status": "generation_error", "error": str(exc)}
    text = resp.get("response", "")
    code = extract_code(text)
    tokens = resp.get("eval_count")
    wd = Path(tempfile.mkdtemp(prefix="llm_bench_", dir="/tmp/opencode"))
    try:
        src = wd / f"main.{EXT[lang]}"
        src.write_text(code, encoding="utf-8")
        t0 = time.perf_counter()
        cmd, info = adapter(lang, src, wd)
        compile_s = time.perf_counter() - t0
        if cmd is None:
            return {"benchmark": bench, "language": lang, "status": "compile_error", "error": str(info),
                    "eval_count": tokens, "generation_s": gen_s}
        stdin_path = ROOT / meta["stdin"] if meta.get("stdin") else None
        fh = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
        try:
            t1 = time.perf_counter()
            proc = subprocess.run(cmd, cwd=info, stdin=fh, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=timeout)
            run_s = time.perf_counter() - t1
        finally:
            if stdin_path:
                fh.close()
        h = hashlib.sha256(proc.stdout).hexdigest()
        return {"benchmark": bench, "language": lang,
                "status": "ok" if proc.returncode == 0 else "runtime_error",
                "eval_count": tokens, "generation_s": gen_s, "compile_s": compile_s, "run_s": run_s,
                "returncode": proc.returncode, "output_sha256": h,
                "output_verified": (h == ref_hash) if ref_hash else None,
                "error": proc.stderr.decode(errors="replace")[-300:] if proc.returncode != 0 else ""}
    finally:
        shutil.rmtree(wd, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--model", default="qwen3.8:27b")
    ap.add_argument("--benchmarks", default="fannkuchredux")
    ap.add_argument("--languages", default="c,cpp,rust,go,csharp,blood,goose,python,javascript")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--run", action="store_true", help="Modell tatsaechlich befragen (sonst nur Status schreiben)")
    args = ap.parse_args()
    out = {
        "status": "pending", "model": args.model, "host": args.host,
        "note": "LLM-Generierungsbenchmark: ein Modell erzeugt Programme je Sprache/Benchmark; gemessen werden eval_count (Output-Tokens), Generierungsdauer, Compile-/Laufzeit und SHA-256-Verifikation gegen die Referenz.",
        "updated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "runs": [],
    }
    if not args.run:
        out["reason"] = "Noch nicht ausgefuehrt. Lokales Ollama-Modell war bei einem Testlauf nicht innert 30 s verfuegbar (17-GB-Modell, Ladezeit/Inferenz zu langsam fuer einen vollstaendigen Lauf). Harness mit --run startbar."
        OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print("Status geschrieben:", OUT)
        return
    meta_all = json.loads((ROOT / "data" / "bench_results_python_js_opt.json").read_text())["meta"]
    ov = json.loads((ROOT / "data" / "output_verification.json").read_text())
    refs = {}
    for b in BENCH:
        for v in ("c", "c_opt"):
            if b in ov and v in ov[b] and ov[b][v].get("sha256"):
                refs[b] = ov[b][v]["sha256"]
                break
    out["status"] = "running"
    for bench in [x.strip() for x in args.benchmarks.split(",") if x.strip()]:
        for lang in [x.strip() for x in args.languages.split(",") if x.strip()]:
            for trial in range(args.trials):
                res = run_one(args.host, args.model, bench, lang, meta_all[bench], refs.get(bench), args.timeout)
                res["trial"] = trial + 1
                out["runs"].append(res)
                print(json.dumps({k: res.get(k) for k in ("benchmark", "language", "status", "eval_count", "generation_s", "output_verified")}), flush=True)
                OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    out["status"] = "done"
    out["updated_at"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()