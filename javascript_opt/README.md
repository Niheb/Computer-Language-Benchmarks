# Optimierte JavaScript-Fassungen

Quellen der Variante `javascript_opt` (Start-Wrapper: `../build_javascript_opt.sh`, Node.js v26.15.0,
`NODE_PATH` zeigt auf `../javascript/node_modules` für `mpzjs`). Die Originale liegen unverändert in
`../javascript/`.

| Benchmark | Änderung | Bemerkung |
|---|---|---|
| binarytrees | Knoten in `Uint32Array` je Worker, echter Aufbau und vollständiges Durchlaufen, Arbeit in Paketen auf festen Worker-Pool | großer Gewinn |
| fannkuchredux | unverändertes Original übernommen (optimierter Entwurf war nicht schneller) | Original |
| fasta | LCG-Periode (139968) einmal je Verteilung erzeugen, Zyklusblöcke wiederholt schreiben | großer Gewinn |
| knucleotide | gemeinsamer Puffer, paralleles Scannen mit Überlappung, 2-Bit-Codes; 3-Basen-Rollingwert, Uint32Array, halbe Worker-Anzahl | sehr großer Gewinn |
| mandelbrot | persistente Worker, dynamische Zeilenblöcke, Cardioid-/Periode-2-Abkürzung | großer Gewinn |
| nbody | alle 5 Körper und 10 Paare in lokalen Skalaren entrollt (in Funktion, damit V8 sie in Registern hält) | knapper Gewinn |
| pidigits | unverändertes Original übernommen (optimierter Entwurf war nicht schneller) | Original |
| regexredux | 8-Mer-Lookup-Tabelle für die neun Zählmuster, Ersetzungskettenlänge direkt im Worker berechnet | großer Gewinn |
| revcomp | gemeinsamer Puffer, parallele Reverse-Complement-Erzeugung in Zeilenblöcken | großer Gewinn |
| spectralnorm | persistenter Worker-Pool, inkrementelle Nenner, 4-fach entrollte Schleifen | knapper Gewinn |

Alle Fassungen liefern für die Benchmark-Eingaben byteweise dieselben Ausgaben wie die Originale.
