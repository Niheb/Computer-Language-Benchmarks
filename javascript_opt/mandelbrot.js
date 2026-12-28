'use strict';

/* Optimized mandelbrot: persistent workers, dynamic row-chunk assignment,
   shared pixel buffer, and a conservative analytic shortcut for points safely
   inside the main cardioid / period-2 bulb. */

const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const os = require('os');
const fs = require('fs');

const LIMIT = 4;
const MAX_ITER = 50;
const ROW_CHUNK = 4;

function writeAll(fd, arr) {
    let off = 0;
    const len = arr.length;
    while (off < len) {
        const n = fs.writeSync(fd, arr, off, len - off, null);
        if (n <= 0) throw new Error('write failed');
        off += n;
    }
}

if (isMainThread) {
    mainThread();
} else {
    workerThread();
}

async function mainThread() {
    let size = +process.argv[2];
    if (!size) size = 16000;
    size = (size + 7) & ~7;
    const bytesPerRow = size >> 3;

    const pixelsSAB = new SharedArrayBuffer(size * bytesPerRow);
    const rSAB = new SharedArrayBuffer(size * 8);
    const initialR = new Float64Array(rSAB);
    const inv = 2 / size;
    for (let xy = 0; xy < size; xy++) {
        const i = inv * xy;
        initialR[xy] = i - 1.5;
    }

    const counterSAB = new SharedArrayBuffer(4);
    const cpu = os.availableParallelism ? os.availableParallelism() : os.cpus().length;
    const nWorkers = Math.max(1, Math.min(cpu, size));

    const exits = [];
    for (let i = 0; i < nWorkers; i++) {
        const worker = new Worker(__filename, {
            workerData: { size, bytesPerRow, pixelsSAB, rSAB, counterSAB }
        });
        exits.push(new Promise((resolve) => worker.on('exit', resolve)));
        worker.on('error', (err) => {
            console.error(err);
            process.exit(1);
        });
    }
    await Promise.all(exits);

    writeAll(1, Buffer.from(`P4\n${size} ${size}\n`, 'ascii'));
    writeAll(1, new Uint8Array(pixelsSAB));
}

function workerThread() {
    const { size, bytesPerRow, pixelsSAB, rSAB, counterSAB } = workerData;
    const pixels = new Uint8Array(pixelsSAB);
    const initialR = new Float64Array(rSAB);
    const counter = new Int32Array(counterSAB);
    const inv = 2 / size;

    for (;;) {
        const y0 = Atomics.add(counter, 0, ROW_CHUNK);
        if (y0 >= size) break;
        const yEnd = y0 + ROW_CHUNK < size ? y0 + ROW_CHUNK : size;
        for (let y = y0; y < yEnd; y++) {
            renderRow(y);
        }
    }

    function renderRow(y) {
        const ci = inv * y - 1.0;
        const rowOffset = y * bytesPerRow;
        const testBand = ci > -0.66 && ci < 0.66;

        for (let xByte = 0; xByte < bytesPerRow; xByte++) {
            const xBase = xByte << 3;
            let res = 0;
            for (let i = 0; i < 8; i += 2) {
                const cr1 = initialR[xBase + i];
                const cr2 = initialR[xBase + i + 1];
                let b = 0;

                let skip = false;
                if (testBand && cr1 > -1.3 && cr1 < 0.3 && cr2 > -1.3 && cr2 < 0.3) {
                    const d1 = cr1 - 0.25;
                    const q1 = d1 * d1 + ci * ci;
                    const inside1 = (q1 * (q1 + d1) < 0.20 * ci * ci) ||
                        ((cr1 + 1) * (cr1 + 1) + ci * ci < 0.05);
                    if (inside1) {
                        const d2 = cr2 - 0.25;
                        const q2 = d2 * d2 + ci * ci;
                        const inside2 = (q2 * (q2 + d2) < 0.20 * ci * ci) ||
                            ((cr2 + 1) * (cr2 + 1) + ci * ci < 0.05);
                        if (inside2) skip = true;
                    }
                }

                if (!skip) {
                    let zr1 = cr1;
                    let zi1 = ci;
                    let zr2 = cr2;
                    let zi2 = ci;

                    for (let j = 0; j < MAX_ITER; j++) {
                        const tr1 = zr1 * zr1;
                        const ti1 = zi1 * zi1;
                        zi1 = 2 * zr1 * zi1 + ci;
                        zr1 = tr1 - ti1 + cr1;

                        if (tr1 + ti1 > LIMIT) {
                            b |= 2;
                            if (b === 3) break;
                        }

                        const tr2 = zr2 * zr2;
                        const ti2 = zi2 * zi2;
                        zi2 = 2 * zr2 * zi2 + ci;
                        zr2 = tr2 - ti2 + cr2;

                        if (tr2 + ti2 > LIMIT) {
                            b |= 1;
                            if (b === 3) break;
                        }
                    }
                }
                res = (res << 2) | b;
            }
            pixels[rowOffset + xByte] = ~res;
        }
    }
}
