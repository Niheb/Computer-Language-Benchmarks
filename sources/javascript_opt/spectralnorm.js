'use strict';

/* Optimized spectralnorm: persistent worker pool, shared Float64Arrays, and
   incremental integer denominators with four-way loop unrolling while keeping
   the exact left-to-right summation order. */

const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const os = require('os');

if (isMainThread) {
    main(+process.argv[2]);
} else {
    workerThread();
}

async function main(n) {
    const bytesPerFloat = Float64Array.BYTES_PER_ELEMENT;
    const sab = new SharedArrayBuffer(3 * bytesPerFloat * n);
    const u = new Float64Array(sab, 0, n);
    const v = new Float64Array(sab, bytesPerFloat * n, n);
    const tmp = new Float64Array(sab, 2 * bytesPerFloat * n, n);
    u.fill(1);

    const cpu = os.availableParallelism ? os.availableParallelism() : os.cpus().length;
    const nWorkers = Math.max(1, Math.min(cpu, n));
    const workers = [];

    for (let i = 0; i < nWorkers; i++) {
        const start = Math.floor(i * n / nWorkers);
        const end = Math.floor((i + 1) * n / nWorkers);
        const worker = new Worker(__filename, {
            workerData: { n, start, end, sab }
        });
        worker.on('error', (err) => {
            console.error(err);
            process.exit(1);
        });
        workers.push(worker);
    }

    function work(name, src, dst) {
        return new Promise((resolve) => {
            let remaining = workers.length;
            for (let i = 0; i < workers.length; i++) {
                const worker = workers[i];
                worker.once('message', () => {
                    if (--remaining === 0) resolve();
                });
                worker.postMessage({ name, src, dst });
            }
        });
    }

    for (let iter = 0; iter < 10; iter++) {
        await work('au', 0, 2);
        await work('atu', 2, 1);
        await work('au', 1, 2);
        await work('atu', 2, 0);
    }

    let vBv = 0;
    let vv = 0;
    for (let i = 0; i < n; i++) {
        vBv += u[i] * v[i];
        vv += v[i] * v[i];
    }
    const result = Math.sqrt(vBv / vv);
    process.stdout.write(result.toFixed(9) + '\n');

    for (let i = 0; i < workers.length; i++) {
        workers[i].postMessage({ name: 'exit' });
    }
}

function workerThread() {
    const { n, start, end, sab } = workerData;
    const bytesPerFloat = Float64Array.BYTES_PER_ELEMENT;
    const u = new Float64Array(sab, 0, n);
    const v = new Float64Array(sab, bytesPerFloat * n, n);
    const w = new Float64Array(sab, 2 * bytesPerFloat * n, n);
    const vecs = [u, v, w];

    parentPort.on('message', (msg) => {
        const name = msg.name;
        if (name === 'au') {
            const src = vecs[msg.src];
            const dst = vecs[msg.dst];
            for (let i = start; i < end; i++) {
                let a = i * (i + 1) / 2 + i + 1;
                let step = i + 1;
                let t = 0;
                let j = 0;
                for (; j + 4 <= n; j += 4) {
                    t += src[j] / a; a += step; step += 1;
                    t += src[j + 1] / a; a += step; step += 1;
                    t += src[j + 2] / a; a += step; step += 1;
                    t += src[j + 3] / a; a += step; step += 1;
                }
                for (; j < n; j++) {
                    t += src[j] / a;
                    a += step;
                    step += 1;
                }
                dst[i] = t;
            }
            parentPort.postMessage({ name: 'done' });
        } else if (name === 'atu') {
            const src = vecs[msg.src];
            const dst = vecs[msg.dst];
            for (let i = start; i < end; i++) {
                let a = i * (i + 1) / 2 + 1;
                let step = i + 2;
                let t = 0;
                let j = 0;
                for (; j + 4 <= n; j += 4) {
                    t += src[j] / a; a += step; step += 1;
                    t += src[j + 1] / a; a += step; step += 1;
                    t += src[j + 2] / a; a += step; step += 1;
                    t += src[j + 3] / a; a += step; step += 1;
                }
                for (; j < n; j++) {
                    t += src[j] / a;
                    a += step;
                    step += 1;
                }
                dst[i] = t;
            }
            parentPort.postMessage({ name: 'done' });
        } else if (name === 'exit') {
            process.exit(0);
        }
    });
}
