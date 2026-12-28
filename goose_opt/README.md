# Optimierte Goose-Programme (goose_opt)

Die zehn Benchmarks aus `goose/` als optimierte Fassung (Variante `goose_opt`).
Gebaut mit `sh build_goose_opt.sh` über `goose build --cc goose_opt/goose_cc.sh`
(Clang 23.1.7, `-O3 -march=native`) nach `build/goose_opt/`.

| Benchmark | Optimierung | goose [s] | goose_opt [s] | Faktor |
|---|---|---:|---:|---:|
| binarytrees | Worker-Threads, Bäume je Tiefe in Chunks, lokale Node-Arrays je Worker | 1.984 | 0.392 | 5.06× |
| fannkuchredux | Worker-Threads über Permutationsblöcke (gerade Blockgröße, Lehmer-Start) | 21.882 | 1.943 | 11.26× |
| fasta | LCG-Periode 139968, zeilenausgerichteter 699840-Zeichen-Block wiederverwendet | 0.930 | 0.007 | 132.9× |
| knucleotide | Tabellen-Lookup statt Verzweigungen in der Nucleotidcodierung | 1.219 | 0.669 | 1.82× |
| mandelbrot | Zeilenband-Jobs auf Worker-Threads, geordnete Ausgabe | 13.683 | 1.438 | 9.52× |
| nbody | Quellcode unverändert, Clang-Buildflags (Fallback) | 3.045 | 1.743 | 1.75× |
| pidigits | lincomb direkt in neue Arrays, sparsames sub_mul_small | 6.737 | 4.813 | 1.40× |
| regexredux | 8-Mer-Lookup-Tabelle für die neun Zählmuster, direkte Ersatzlängenberechnung | 1.442 | 0.339 | 4.26× |
| revcomp | stdin am Stück, direkter Header-/Sequenzscan, ein Ausgabepuffer | 0.236 | 0.139 | 1.69× |
| spectralnorm | Worker-Threads für zeilenweise Matrix-Vektor-Produkte | 1.337 | 0.257 | 5.21× |

Alle Ausgaben sind byteweise identisch mit den Referenzen (`output_verification.json`).
Als Profiler standen `perf`, `valgrind`, `gprof` und `hyperfine` zur Verfügung.
