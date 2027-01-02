'use strict';

/* Optimized revcomp.
   - The whole input is read into shared memory and compacted in place
     (headers kept separately, newlines removed).
   - Reverse-complement output is produced in parallel into a second shared
     buffer by line chunks; output matches the original including uppercase
     complements and 60-column wrapping.
*/

const fs = require('fs');
const os = require('os');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');

const COMP = new Uint8Array(256);
(function buildComplement() {
    const pairs = [
        [65, 84], [97, 84],   // A/a -> T
        [66, 86], [98, 86],   // B/b -> V
        [67, 71], [99, 71],   // C/c -> G
        [68, 72], [100, 72],  // D/d -> H
        [71, 67], [103, 67],  // G/g -> C
        [72, 68], [104, 68],  // H/h -> D
        [75, 77], [107, 77],  // K/k -> M
        [77, 75], [109, 75],  // M/m -> K
        [78, 78], [110, 78],  // N/n -> N
        [82, 89], [114, 89],  // R/r -> Y
        [83, 83], [115, 83],  // S/s -> S
        [84, 65], [116, 65],  // T/t -> A
        [85, 65], [117, 65],  // U/u -> A
        [86, 66], [118, 66],  // V/v -> B
        [87, 87], [119, 87],  // W/w -> W
        [89, 82], [121, 82]   // Y/y -> R
    ];
    for (const [a, b] of pairs) COMP[a] = b;
})();

function readStdinShared() {
    let stat = null;
    try { stat = fs.fstatSync(0); } catch (e) { stat = null; }
    if (stat && stat.isFile() && stat.size > 0) {
        const size = stat.size;
        const sab = new SharedArrayBuffer(size);
        const buf = Buffer.from(sab);
        let off = 0;
        while (off < size) {
            const n = fs.readSync(0, buf, off, size - off, null);
            if (n <= 0) break;
            off += n;
        }
        return { sab, len: off };
    }
    const data = fs.readFileSync(0);
    const sab = new SharedArrayBuffer(data.length);
    new Uint8Array(sab).set(data);
    return { sab, len: data.length };
}

function writeAll(fd, arr) {
    let off = 0;
    const len = arr.length;
    const wait = new Int32Array(new SharedArrayBuffer(4));
    while (off < len) {
        try {
            const n = fs.writeSync(fd, arr, off, len - off, null);
            if (n <= 0) throw new Error('write failed');
            off += n;
        } catch (e) {
            if (e && e.code === 'EAGAIN') { Atomics.wait(wait, 0, 0, 1); continue; }
            throw e;
        }
    }
}

if (isMainThread) {
    main().catch((err) => {
        console.error(err);
        process.exit(1);
    });
} else {
    worker();
}

async function main() {
    const { sab, len } = readStdinShared();
    const raw = new Uint8Array(sab);
    const records = [];

    let r = 0;
    let w = 0;
    while (r < len) {
        if (raw[r] === 62) {
            const hs = r;
            while (r < len && raw[r] !== 10) r++;
            const contentEnd = r;
            const hlen = contentEnd - hs;
            const header = Buffer.allocUnsafe(hlen + 1);
            for (let k = 0; k < hlen; k++) header[k] = raw[hs + k];
            header[hlen] = 10;
            if (r < len && raw[r] === 10) r++;

            const rec = { header, baseStart: w, M: 0, outSeqStart: 0 };
            records.push(rec);

            let atLineStart = true;
            while (r < len) {
                const b = raw[r];
                if (atLineStart && b === 62) break;
                if (b === 10) {
                    atLineStart = true;
                } else {
                    raw[w++] = b;
                    rec.M++;
                    atLineStart = false;
                }
                r++;
            }
        } else {
            // Fallback for unexpected leading data without a header.
            r++;
        }
    }

    let outPos = 0;
    for (const rec of records) {
        rec.headerOffset = outPos;
        outPos += rec.header.length;
        rec.outSeqStart = outPos;
        const lines = Math.ceil(rec.M / 60);
        outPos += rec.M + lines;
    }

    const outSAB = new SharedArrayBuffer(outPos);
    const outU8 = new Uint8Array(outSAB);
    for (const rec of records) {
        outU8.set(rec.header, rec.headerOffset);
    }

    const CHUNK_LINES = 4096;
    const tasks = [];
    for (const rec of records) {
        const lines = Math.ceil(rec.M / 60);
        for (let l = 0; l < lines; l += CHUNK_LINES) {
            tasks.push({
                baseStart: rec.baseStart,
                M: rec.M,
                outSeqStart: rec.outSeqStart,
                lineStart: l,
                lineCount: Math.min(CHUNK_LINES, lines - l)
            });
        }
    }

    if (tasks.length > 0) {
        const counterSAB = new SharedArrayBuffer(4);
        const cpu = os.availableParallelism ? os.availableParallelism() : os.cpus().length;
        const nWorkers = Math.max(1, Math.min(cpu, tasks.length, 64));
        const exits = [];
        for (let i = 0; i < nWorkers; i++) {
            const worker = new Worker(__filename, {
                workerData: { inpSAB: sab, outSAB, tasks, counterSAB }
            });
            exits.push(new Promise((resolve) => worker.on('exit', resolve)));
            worker.on('error', (err) => {
                console.error(err);
                process.exit(1);
            });
        }
        await Promise.all(exits);
    }

    writeAll(1, outU8);
}

function worker() {
    const { inpSAB, outSAB, tasks, counterSAB } = workerData;
    const inp = new Uint8Array(inpSAB);
    const out = new Uint8Array(outSAB);
    const counter = new Int32Array(counterSAB);

    for (;;) {
        const ti = Atomics.add(counter, 0, 1);
        if (ti >= tasks.length) break;
        const t = tasks[ti];
        const endLine = t.lineStart + t.lineCount;
        for (let l = t.lineStart; l < endLine; l++) {
            const j = l * 60;
            const bases = Math.min(60, t.M - j);
            let src = t.baseStart + t.M - 1 - j;
            let dst = t.outSeqStart + l * 61;
            for (let k = 0; k < bases; k++) {
                out[dst++] = COMP[inp[src--]];
            }
            out[dst] = 10;
        }
    }
}
