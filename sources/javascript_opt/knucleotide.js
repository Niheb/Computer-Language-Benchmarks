'use strict';

/* Optimized knucleotide.
   - stdin is read once into a SharedArrayBuffer; workers scan raw byte ranges
     with a small overlap so every 1/2-mer and query pattern is counted once.
   - Counts match the original program's frequency loop (including its window
     range) exactly; the few excluded tail windows are subtracted afterwards.
   - First-occurrence order is preserved for stable frequency tie sorting.
*/

const fs = require('fs');
const os = require('os');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');

const TARGET = new Int8Array([3, 3, 1, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 1, 0, 3, 1]);
const CODE = new Uint8Array(256);
CODE.fill(3);
CODE[97] = 0;   // a
CODE[116] = 1;  // t
CODE[99] = 2;   // c
CODE[103] = 3;  // g

if (isMainThread) {
    main().catch((err) => {
        console.error(err);
        process.exit(1);
    });
} else {
    worker();
}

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

async function main() {
    const { sab, len } = readStdinShared();
    const raw = new Uint8Array(sab);
    const rawBuf = Buffer.from(sab, 0, len);

    let seqStart = len;
    const hp = rawBuf.indexOf('>THREE');
    if (hp >= 0) {
        const nl = rawBuf.indexOf(10, hp);
        seqStart = nl >= 0 ? nl + 1 : len;
    }

    const cpu = os.availableParallelism ? os.availableParallelism() : os.cpus().length;
    const nWorkers = Math.max(1, Math.min(Math.ceil(cpu / 2), 32));
    const totalRaw = len - seqStart;
    const results = new Array(nWorkers);
    let msgLeft = nWorkers;

    const done = new Promise((resolve) => {
        if (totalRaw <= 0) {
            for (let i = 0; i < nWorkers; i++) {
                results[i] = {
                    cnt1: [0, 0, 0, 0],
                    cnt2: new Array(16).fill(0),
                    q: [0, 0, 0, 0, 0],
                    bases: 0
                };
            }
            resolve();
            return;
        }
        for (let w = 0; w < nWorkers; w++) {
            const start = seqStart + Math.floor(totalRaw * w / nWorkers);
            const end = w === nWorkers - 1
                ? len
                : seqStart + Math.floor(totalRaw * (w + 1) / nWorkers);
            const worker = new Worker(__filename, {
                workerData: { sab, start, end, seqStart, index: w }
            });
            worker.on('message', (msg) => {
                results[msg.index] = msg;
                if (--msgLeft === 0) resolve();
            });
            worker.on('error', (err) => {
                console.error(err);
                process.exit(1);
            });
        }
    });

    await done;

    const cnt1 = new Uint32Array(4);
    const cnt2 = new Uint32Array(16);
    const qCounts = new Float64Array(5);
    let N = 0;
    for (let w = 0; w < nWorkers; w++) {
        const r = results[w];
        if (!r) continue;
        for (let i = 0; i < 4; i++) cnt1[i] += r.cnt1[i];
        for (let i = 0; i < 16; i++) cnt2[i] += r.cnt2[i];
        for (let i = 0; i < 5; i++) qCounts[i] += r.q[i];
        N += r.bases;
    }

    // Extract the last at most 36 bases for correcting the window range.
    const tailTmp = new Uint8Array(36);
    let tm = 0;
    for (let p = len - 1; p >= seqStart && tm < 36; p--) {
        const b = raw[p];
        if (b === 10 || b === 13) continue;
        tailTmp[tm++] = CODE[b];
    }
    const lastBases = new Uint8Array(tm);
    for (let i = 0; i < tm; i++) lastBases[tm - 1 - i] = tailTmp[i];

    const configs = [
        { L: 1, kind: 1 },
        { L: 2, kind: 2 },
        { L: 3, qi: 0 },
        { L: 4, qi: 1 },
        { L: 6, qi: 2 },
        { L: 12, qi: 3 },
        { L: 18, qi: 4 }
    ];

    for (const cfg of configs) {
        const L = cfg.L;
        if (N < 2 * L) {
            if (cfg.kind === 1) cnt1.fill(0);
            else if (cfg.kind === 2) cnt2.fill(0);
            else qCounts[cfg.qi] = 0;
            continue;
        }
        const sStart = N - 2 * L + 1;
        const sEnd = N - L;
        for (let s = sStart; s <= sEnd; s++) {
            const off = s - (N - tm);
            if (cfg.kind === 1) {
                cnt1[lastBases[off]]--;
            } else if (cfg.kind === 2) {
                const key = (lastBases[off] << 2) | lastBases[off + 1];
                cnt2[key]--;
            } else {
                let ok = true;
                for (let k = 0; k < L; k++) {
                    if (lastBases[off + k] !== TARGET[k]) {
                        ok = false;
                        break;
                    }
                }
                if (ok) qCounts[cfg.qi]--;
            }
        }
    }

    // Determine first-occurrence order for keys that remain present.
    const need1 = cnt1[0] > 0 ? 1 : 0;
    let needed1 = 0;
    for (let i = 0; i < 4; i++) if (cnt1[i] > 0) needed1++;
    let needed2 = 0;
    for (let i = 0; i < 16; i++) if (cnt2[i] > 0) needed2++;
    const order1 = [];
    const order2 = [];
    const seen1 = new Uint8Array(4);
    const seen2 = new Uint8Array(16);
    let prev = -1;
    for (let p = seqStart; p < len && (order1.length < needed1 || order2.length < needed2); p++) {
        const b = raw[p];
        if (b === 10 || b === 13) continue;
        const c = CODE[b];
        if (cnt1[c] > 0 && !seen1[c]) {
            seen1[c] = 1;
            order1.push(c);
        }
        if (prev >= 0) {
            const key = (prev << 2) | c;
            if (cnt2[key] > 0 && !seen2[key]) {
                seen2[key] = 1;
                order2.push(key);
            }
        }
        prev = c;
    }

    const pos1 = new Int32Array(4);
    order1.forEach((k, i) => { pos1[k] = i; });
    const pos2 = new Int32Array(16);
    order2.forEach((k, i) => { pos2[k] = i; });
    const keys1 = order1.slice().sort((a, b) =>
        (cnt1[b] - cnt1[a]) || (pos1[a] - pos1[b]));
    const keys2 = order2.slice().sort((a, b) =>
        (cnt2[b] - cnt2[a]) || (pos2[a] - pos2[b]));

    const keyMap = ['A', 'T', 'C', 'G'];
    function keyToString(key, length) {
        let s = '';
        for (let i = 0; i < length; i++) {
            s = keyMap[key & 3] + s;
            key >>= 2;
        }
        return s;
    }

    function freqBlock(length, counts, keys) {
        const denom = N - length + 1;
        const lines = [];
        for (let i = 0; i < keys.length; i++) {
            const key = keys[i];
            const name = keyToString(key, length);
            const pct = (counts[key] * 100 / denom).toFixed(3);
            lines.push(name + ' ' + pct + '\n');
        }
        lines.push('\n');
        return lines.join('');
    }

    const queries = [
        'GGT',
        'GGTA',
        'GGTATT',
        'GGTATTTTAATT',
        'GGTATTTTAATTTATAGT'
    ];

    let out = '';
    out += freqBlock(1, cnt1, keys1);
    out += freqBlock(2, cnt2, keys2);
    for (let i = 0; i < 5; i++) {
        out += qCounts[i] + '\t' + queries[i] + '\n';
    }
    process.stdout.write(out);
}

function worker() {
    const { sab, start, end, seqStart, index } = workerData;
    const raw = new Uint8Array(sab);
    const cnt1 = new Uint32Array(4);
    const cnt2 = new Uint32Array(16);
    let q3 = 0, q4 = 0, q6 = 0, q12 = 0, q18 = 0;
    let bases = 0;

    let warmStart = start;
    if (warmStart > seqStart) {
        let need = 18;
        let p = warmStart - 1;
        while (p >= seqStart && need > 0) {
            const b = raw[p];
            if (b !== 10 && b !== 13) need--;
            p--;
        }
        warmStart = p + 1;
        if (warmStart < seqStart) warmStart = seqStart;
    }

    let k3 = 0;
    let progress = 0;
    let warmBases = 0;

    const warmEnd = start < end ? start : end;
    for (let idx = warmStart; idx < warmEnd; idx++) {
        const b = raw[idx];
        if (b < 65) continue;
        const c = CODE[b];
        warmBases++;
        if (progress !== 0) {
            if (c === TARGET[progress]) {
                progress++;
                if (progress === 18) progress = 0;
            } else {
                progress = 0;
            }
        }
        k3 = ((k3 << 2) | c) & 63;
        if (k3 === 61) progress = 3;
    }

    let canCnt2 = warmBases > 0;
    for (let idx = start; idx < end; idx++) {
        const b = raw[idx];
        if (b < 65) continue;
        const c = CODE[b];
        bases++;
        cnt1[c]++;
        k3 = ((k3 << 2) | c) & 63;
        if (canCnt2) cnt2[k3 & 15]++;
        else canCnt2 = true;

        if (progress !== 0) {
            if (c === TARGET[progress]) {
                progress++;
                if (progress === 4) q4++;
                else if (progress === 6) q6++;
                else if (progress === 12) q12++;
                else if (progress === 18) {
                    q18++;
                    progress = 0;
                }
            } else {
                progress = 0;
            }
        }
        if (k3 === 61) {
            q3++;
            progress = 3;
        }
    }

    parentPort.postMessage({
        index,
        cnt1: [cnt1[0], cnt1[1], cnt1[2], cnt1[3]],
        cnt2: Array.from(cnt2),
        q: [q3, q4, q6, q12, q18],
        bases
    });
}
