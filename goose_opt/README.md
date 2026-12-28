# Optimierte Goose-Programme (goose_opt)

Die zehn Benchmarks aus `goose/` als optimierte Fassung (Variante `goose_opt`).
Gebaut mit `sh build_goose_opt.sh` über `goose build --cc goose_opt/goose_cc.sh`
(Clang 23.1.7, `-O3 -march=native`) nach `build/goose_opt/`.
Für den fairen Quellcode-vs-Compiler-Vergleich baut `build_goose_opt_gcc.sh`
dieselben Quellen zusätzlich mit GCC 16.2.1 (`-O3 -march=native -flto`) nach
`build/goose_opt_gcc/`.

**Auswahlregel:** Eine Änderung wird nur behalten, wenn sie über 5 Läufe
reproduzierbar schneller ist (mindestens 5 % Mittelwertverbesserung und
95-%-Bootstrap-CI des Speedups > 1); sonst bleibt die Originalquelle bzw. ein
Fallback. Der Quellcode-Effekt (`goose` → `goose_opt_gcc`, gleicher Compiler)
und der Compiler-Effekt (`goose_opt_gcc` → `goose_opt`, Clang) werden getrennt
ausgewiesen (`goose_compiler_comparison.json`, `goose_compiler_table.adoc`).

| Benchmark | Optimierung | goose [s] | goose_opt [s] | Faktor |
|---|---|---:|---:|---:|
| binarytrees | Worker-Threads (auf 6 begrenzt, ~180 MiB statt ~285 MiB), Bäume je Tiefe in Chunks | 1.984 | 0.409 | 4.85× |
| fannkuchredux | Worker-Threads über Permutationsblöcke (gerade Blockgröße, Lehmer-Start) | 21.882 | 1.943 | 11.26× |
| fasta | LCG-Periode 139968, zeilenausgerichteter 699840-Zeichen-Block wiederverwendet | 0.930 | 0.007 | 132.9× |
| knucleotide | Tabellen-Lookup statt Verzweigungen in der Nucleotidcodierung | 1.229 | 0.686 | 1.79× |
| mandelbrot | Zeilenband-Jobs auf Worker-Threads, geordnete Ausgabe, Cardioid-/Perioden-2-Abkürzung | 13.723 | 0.459 | 29.92× |
| nbody | Quellcode unverändert, Clang-Buildflags (Fallback; GCC-Bau bringt keinen Vorteil) | 3.045 | 1.743 | 1.75× |
| pidigits | GMP-Anbindung über schmalen Sidecar-Header (extern fn), wie C/C++/Blood | 6.737 | 0.467 | 14.42× |
| regexredux | 8-Mer-Lookup-Tabelle für die neun Zählmuster, direkte Ersatzlängenberechnung | 1.442 | 0.339 | 4.26× |
| revcomp | stdin am Stück, direkter Header-/Sequenzscan, ein Ausgabepuffer | 0.236 | 0.139 | 1.69× |
| spectralnorm | Worker-Threads für zeilenweise Matrix-Vektor-Produkte | 1.334 | 0.254 | 5.25× |

Alle Ausgaben sind byteweise identisch mit den Referenzen (`output_verification.json`);
die Speedups mit Bootstrap-95-%-CI stehen in `goose_significance.json`.
Verwendete Profiler: `perf` (Hotspots), `valgrind`, `gprof` und `hyperfine` – alle
waren bereits installiert.
