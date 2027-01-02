'use strict';

/* Optimized regexredux.
   - The nine regex counts are computed with a 8-mer lookup table and fixed
     length greedy matching (all patterns are length 8), avoiding huge match
     arrays.
   - The replacement chain's final length is computed directly in a worker
     from the raw input (after removing headers/newlines in place), instead of
     allocating several 49 MiB intermediate strings.
*/

const fs = require('fs');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');

const SOURCES = [
    'agggtaaa|tttaccct',
    '[cgt]gggtaaa|tttaccc[acg]',
    'a[act]ggtaaa|tttacc[agt]t',
    'ag[act]gtaaa|tttac[agt]ct',
    'agg[act]taaa|ttta[agt]cct',
    'aggg[acg]aaa|ttt[cgt]ccct',
    'agggt[cgt]aa|tt[acg]accct',
    'agggta[cgt]a|t[acg]taccct',
    'agggtaa[cgt]|[acg]ttaccct'
];

if (isMainThread) {
    main().catch((err) => {
        console.error(err);
        process.exit(1);
    });
} else {
    worker();
}

function main() {
    const raw = fs.readFileSync(0);
    const initialLen = raw.length;
    const ascii = raw.toString('ascii');

    const length = raw.length;
    const ab = new ArrayBuffer(length);
    new Uint8Array(ab).set(raw);
    const offset = 0;

    const workerPromise = new Promise((resolve, reject) => {
        const w = new Worker(__filename, {
            workerData: { ab, offset, length },
            transferList: [ab]
        });
        w.on('message', (msg) => resolve(msg.endLen));
        w.on('error', reject);
    });

    const data = ascii.replace(/^>.*\n|\n/mg, '');
    const cleanedLen = data.length;

    // Build 65536-entry mask table for all 8-base words.
    const A = 1, C = 2, G = 4, T = 8;
    const PAT = [
        [[A, G, G, G, T, A, A, A], [T, T, T, A, C, C, C, T]],
        [[C | G | T, G, G, G, T, A, A, A], [T, T, T, A, C, C, C, A | C | G]],
        [[A, A | C | T, G, G, T, A, A, A], [T, T, T, A, C, C, A | G | T, T]],
        [[A, G, A | C | T, G, T, A, A, A], [T, T, T, A, C, A | G | T, C, T]],
        [[A, G, G, A | C | T, T, A, A, A], [T, T, T, A, A | G | T, C, C, T]],
        [[A, G, G, G, A | C | G, A, A, A], [T, T, T, C | G | T, C, C, C, T]],
        [[A, G, G, G, T, C | G | T, A, A], [T, T, A | C | G, A, C, C, C, T]],
        [[A, G, G, G, T, A, C | G | T, A], [T, A | C | G, T, A, C, C, C, T]],
        [[A, G, G, G, T, A, A, C | G | T], [A | C | G, T, T, A, C, C, C, T]]
    ];
    const TABLE = new Uint16Array(65536);
    for (let key = 0; key < 65536; key++) {
        const d7 = key & 3;
        const d6 = (key >> 2) & 3;
        const d5 = (key >> 4) & 3;
        const d4 = (key >> 6) & 3;
        const d3 = (key >> 8) & 3;
        const d2 = (key >> 10) & 3;
        const d1 = (key >> 12) & 3;
        const d0 = (key >> 14) & 3;
        const m0 = 1 << d0, m1 = 1 << d1, m2 = 1 << d2, m3 = 1 << d3;
        const m4 = 1 << d4, m5 = 1 << d5, m6 = 1 << d6, m7 = 1 << d7;
        let mask = 0;
        for (let r = 0; r < 9; r++) {
            const defs = PAT[r];
            for (let a = 0; a < 2; a++) {
                const p = defs[a];
                if ((p[0] & m0) && (p[1] & m1) && (p[2] & m2) && (p[3] & m3) &&
                    (p[4] & m4) && (p[5] & m5) && (p[6] & m6) && (p[7] & m7)) {
                    mask |= (1 << r);
                    break;
                }
            }
        }
        TABLE[key] = mask;
    }

    const CMAP = new Uint8Array(256);
    CMAP.fill(255);
    CMAP[65] = 0; CMAP[97] = 0;
    CMAP[67] = 1; CMAP[99] = 1;
    CMAP[71] = 2; CMAP[103] = 2;
    CMAP[84] = 3; CMAP[116] = 3;

    const counts = new Float64Array(9);
    const blockUntil = new Int32Array(9);
    const len = data.length;
    let key = 0;
    let run = 0;

    for (let i = 0; i < len; i++) {
        const c = CMAP[data.charCodeAt(i)];
        if (c === 255) {
            key = 0;
            run = 0;
            continue;
        }
        key = ((key << 2) | c) & 65535;
        run++;
        if (run >= 8) {
            const mask = TABLE[key];
            if (mask !== 0) {
                for (let r = 0; r < 9; r++) {
                    const bit = 1 << r;
                    if ((mask & bit) && i >= blockUntil[r]) {
                        counts[r]++;
                        blockUntil[r] = i + 8;
                    }
                }
            }
        }
    }

    return workerPromise.then((endLen) => {
        let out = '';
        for (let r = 0; r < 9; r++) {
            out += SOURCES[r] + ' ' + counts[r] + '\n';
        }
        out += '\n' + initialLen + '\n' + cleanedLen + '\n' + endLen + '\n';
        process.stdout.write(out);
    });
}

function worker() {
    const { ab, offset, length } = workerData;
    const u = new Uint8Array(ab, offset, length);

    // In-place removal of header lines and newlines, matching /^>.*\n|\n/mg.
    let w = 0;
    let atLineStart = true;
    for (let r = 0; r < length; r++) {
        const b = u[r];
        if (atLineStart && b === 62) {
            while (r < length && u[r] !== 10) r++;
            atLineStart = true;
            continue;
        }
        if (b === 10) {
            atLineStart = true;
            continue;
        }
        u[w++] = b;
        atLineStart = false;
    }

    const n = w;
    let i = 0;
    let tprimeLen = 0;
    let reduction = 0;
    let open = 0;
    let gap = 0;

    while (i < n) {
        const b0 = u[i];
        let mlen = 0;

        // R1: /tHa[Nt]/g
        if (b0 === 116 && u[i + 1] === 72 && u[i + 2] === 97 &&
            (u[i + 3] === 78 || u[i + 3] === 116)) {
            mlen = 4;
        } else {
            const b1 = u[i + 1];
            const b2 = u[i + 2];
            // R2: /aND|caN|Ha[DS]|WaS/g
            if ((b0 === 97 && b1 === 78 && b2 === 68) ||
                (b0 === 99 && b1 === 97 && b2 === 78) ||
                (b0 === 72 && b1 === 97 && (b2 === 68 || b2 === 83)) ||
                (b0 === 87 && b1 === 97 && b2 === 83)) {
                mlen = 3;
            } else if (b0 === 97 && (b1 === 78 || b1 === 83)) {
                // R3: /a[NSt]|BY/g ("aN" or "aS")
                mlen = 2;
            } else if (b0 === 97 && b1 === 116) {
                // "at" is pre-empted when R1 starts at the 't'
                if (!(u[i + 2] === 72 && u[i + 3] === 97 &&
                    (u[i + 4] === 78 || u[i + 4] === 116))) {
                    mlen = 2;
                }
            } else if (b0 === 66 && b1 === 89) {
                // "BY"
                mlen = 2;
            }
        }

        if (mlen !== 0) {
            tprimeLen++;
            if (!open) {
                open = 1;
                gap = 0;
            } else if (gap > 0) {
                reduction += gap + 1;
                open = 0;
                gap = 0;
            }
            i += mlen;
        } else {
            tprimeLen++;
            if (open) gap++;
            i++;
        }
    }

    const endLen = tprimeLen - reduction;
    parentPort.postMessage({ endLen });
}
