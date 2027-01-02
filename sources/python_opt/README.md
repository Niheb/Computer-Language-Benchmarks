# Optimierte Python-Fassungen

Quellen der Variante `python_opt` (Start-Wrapper: `../build_python_opt.sh`, Aufruf wie `python_jit`:
CPython 3.14.7 mit `PYTHON_JIT=1`, `-OO` und `../support/python/run_fork.py` für `fork`).
Die Originale liegen unverändert in `../python/`.

| Benchmark | Änderung | Bemerkung |
|---|---|---|
| binarytrees | Bäume werden weiterhin vollständig aufgebaut und durchlaufen; Arbeit je Tiefe in größeren Paketen an den Pool | nur leichter Gewinn |
| fannkuchredux | Permutationserzeugung und Flip-Zählung zusammengeführt, Kopier-/Generator-Overhead reduziert | leichter Gewinn |
| fasta | Lookup-Tabelle mit Bereichsgrenzen statt bisect_right je Zustand, LCG-Zustände einmal erzeugt, Zyklusblöcke in großen Blöcken | sehr großer Gewinn |
| knucleotide | nur benötigte Muster per `bytes.count`, überlappende Dinukleotide aus Mononukleotid- und Übergangszahlen abgeleitet, parallel | großer Gewinn |
| mandelbrot | innere Schleife entrollt, dynamische Zeilenblöcke parallel | mittlerer Gewinn |
| nbody | alle 5 Körper und 10 Paare in lokale Skalarvariablen entrollt, Operationsreihenfolge beibehalten | mittlerer Gewinn |
| pidigits | unverändertes Original übernommen (optimierter Entwurf war nicht schneller) | Original |
| regexredux | unverändertes Original übernommen (optimierter Entwurf war nicht schneller) | Original |
| revcomp | unverändertes Original übernommen (optimierter Entwurf war nicht schneller) | Original |
| spectralnorm | Nenner fortlaufend addiert, acht Zeilen je Schleifendurchlauf, parallel über alle Kerne | großer Gewinn |

Alle Fassungen liefern für die Benchmark-Eingaben byteweise dieselben Ausgaben wie die Originale.
