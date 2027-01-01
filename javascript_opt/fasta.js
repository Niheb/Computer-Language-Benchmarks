'use strict';

/* Optimized fasta: The LCG (mod 139968) has full period 139968. Both random
   sequences are generated once per period and emitted as repeated line blocks
   (width 60); the ALU sequence is also written as a cycle block. */

const fs = require('fs');

const LINE_LEN = 60;
const IM = 139968;
const IA = 3877;
const IC = 29573;
const SEED = 42;

const ALU =
    'GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTG' +
    'GGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGA' +
    'GACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAA' +
    'AATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAAT' +
    'CCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAAC' +
    'CCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTG' +
    'CACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA';

const AC = [
    [97, 0.27], [99, 0.12], [103, 0.12], [116, 0.27],
    [66, 0.02], [68, 0.02], [72, 0.02], [75, 0.02],
    [77, 0.02], [78, 0.02], [82, 0.02], [83, 0.02],
    [86, 0.02], [87, 0.02], [89, 0.02]
];

const HS = [
    [97, 0.3029549426680], [99, 0.1979883004921],
    [103, 0.1975473066391], [116, 0.3015094502008]
];

function gcd(a, b) {
    while (b) {
        const t = a % b;
        a = b;
        b = t;
    }
    return a;
}

function writeAll(fd, buf) {
    let off = 0;
    const len = buf.length;
    while (off < len) {
        const n = fs.writeSync(fd, buf, off, len - off, null);
        if (n <= 0) throw new Error('write failed');
        off += n;
    }
}

function makeTable(genes) {
    const cum = [];
    let p = 0;
    for (let i = 0; i < genes.length; i++) {
        p += genes[i][1];
        cum.push(p, genes[i][0]);
    }
    const count = cum.length / 2;
    const table = new Uint8Array(IM);
    for (let l = 0; l < IM; l++) {
        const rand = l / IM;
        let code = cum[(count - 1) * 2 + 1];
        for (let k = 0; k < count; k++) {
            if (rand < cum[k * 2]) {
                code = cum[k * 2 + 1];
                break;
            }
        }
        table[l] = code;
    }
    return table;
}

function advanceSeed(seed, steps) {
    let a = IA;
    let c = IC;
    let s = seed;
    let n = steps;
    while (n > 0) {
        if (n & 1) s = (a * s + c) % IM;
        c = (c * (a + 1)) % IM;
        a = (a * a) % IM;
        n >>>= 1;
    }
    return s;
}

function makePeriod(table, startSeed) {
    const period = new Uint8Array(IM);
    let s = startSeed;
    for (let i = 0; i < IM; i++) {
        s = (s * IA + IC) % IM;
        period[i] = table[s];
    }
    return period;
}

function makeBlock(period, periodStr) {
    const plen = periodStr ? periodStr.length : period.length;
    const clen = plen / gcd(plen, LINE_LEN) * LINE_LEN;
    const lines = clen / LINE_LEN;
    const block = Buffer.allocUnsafe(lines * (LINE_LEN + 1));
    let o = 0;
    for (let l = 0; l < lines; l++) {
        let pos = (l * LINE_LEN) % plen;
        for (let j = 0; j < LINE_LEN; j++) {
            block[o++] = periodStr ? periodStr.charCodeAt(pos) : period[pos];
            pos++;
            if (pos === plen) pos = 0;
        }
        block[o++] = 10;
    }
    return block;
}

function writeSequence(period, periodStr, total) {
    const plen = periodStr ? periodStr.length : period.length;
    const block = makeBlock(period, periodStr);
    const clen = plen / gcd(plen, LINE_LEN) * LINE_LEN;
    const full = Math.floor(total / clen);
    const rem = total % clen;

    if (full > 0) {
        const copies = Math.max(1, Math.min(full, Math.floor((8 << 20) / block.length)));
        let chunk;
        if (copies > 1) {
            chunk = Buffer.allocUnsafe(block.length * copies);
            for (let i = 0; i < copies; i++) block.copy(chunk, i * block.length);
        } else {
            chunk = block;
        }
        let left = full;
        while (left >= copies) {
            writeAll(1, chunk);
            left -= copies;
        }
        for (let i = 0; i < left; i++) writeAll(1, block);
    }

    const fullLines = Math.floor(rem / LINE_LEN);
    const partial = rem % LINE_LEN;
    if (fullLines > 0)
        writeAll(1, block.subarray(0, fullLines * (LINE_LEN + 1)));
    if (partial > 0) {
        const off = fullLines * (LINE_LEN + 1);
        writeAll(1, block.subarray(off, off + partial));
        writeAll(1, Buffer.from([10]));
    }
}

function main() {
    const n = +process.argv[2];
    const tabAC = makeTable(AC);
    const tabHS = makeTable(HS);
    const periodIub = makePeriod(tabAC, SEED);
    const seed2 = advanceSeed(SEED, n * 3);
    const periodHs = makePeriod(tabHS, seed2);

    writeAll(1, Buffer.from('>ONE Homo sapiens alu\n'));
    writeSequence(null, ALU, n * 2);
    writeAll(1, Buffer.from('>TWO IUB ambiguity codes\n'));
    writeSequence(periodIub, null, n * 3);
    writeAll(1, Buffer.from('>THREE Homo sapiens frequency\n'));
    writeSequence(periodHs, null, n * 5);
}

main();
