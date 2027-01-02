'use strict';

/* Optimierte Fassung von binarytrees-node-6.js:
   - Knoten liegen in einem Uint32Array je Worker (linkes Kind als Index; das rechte
     Kind liegt im Preorder-Aufbau bei idx + 2^depth), kein Objekt-GC-Druck.
   - Die Bäume werden tatsächlich aufgebaut und vollständig durchlaufen.
   - Die Arbeiten je Tiefe werden in viele Pakete auf einen festen Worker-Pool verteilt. */

const { Worker, isMainThread, parentPort } = require('worker_threads');
const os = require('os');

const MIN_DEPTH = 4;
const LEAF = 0xffffffff;

if (isMainThread) {
    main().catch((err) => { console.error(err); process.exit(1); });
} else {
    workerMain();
}

function makeOps() {
    let tree = null;
    let used = 0;

    function resize(depth) {
        const nodes = (1 << (depth + 1)) - 1;
        if (!tree || tree.length < nodes) tree = new Uint32Array(nodes);
    }

    // Preorder-Aufbau: linker Teilbaum belegt die nächsten 2^depth-1 Knoten.
    function build(depth) {
        const idx = used++;
        if (depth > 0) {
            tree[idx] = build(depth - 1);
            build(depth - 1);
        } else {
            tree[idx] = LEAF;
        }
        return idx;
    }

    function check(idx, depth) {
        if (depth === 0) return 1;
        return 1 + check(tree[idx], depth - 1) + check(idx + (1 << depth), depth - 1);
    }

    function buildTree(depth) {
        resize(depth);
        used = 0;
        return build(depth);
    }

    function many(depth, count) {
        resize(depth);
        let total = 0;
        for (let i = 0; i < count; i++) {
            used = 0;
            const root = build(depth);
            total += check(root, depth);
        }
        return total;
    }

    return { buildTree: buildTree, checkTree: check, many: many };
}

function workerMain() {
    const ops = makeOps();
    parentPort.on('message', (job) => {
        if (!job) { process.exit(0); }
        parentPort.postMessage({ depth: job.depth, sum: ops.many(job.depth, job.count) });
    });
}

async function main() {
    const maxDepth = Math.max(MIN_DEPTH + 2, parseInt(process.argv[2], 10));
    const stretchDepth = maxDepth + 1;
    const lines = [];

    {
        const ops = makeOps();
        const root = ops.buildTree(stretchDepth);
        lines.push(`stretch tree of depth ${stretchDepth}\t check: ${ops.checkTree(root, stretchDepth)}`);
    }

    // Lang lebender Baum: aufgebaut vor den Tiefen, geprüft am Ende (wie im Original).
    const longOps = makeOps();
    const longRoot = longOps.buildTree(maxDepth);

    const cpu = Math.max(1, os.availableParallelism ? os.availableParallelism() : os.cpus().length);
    const tasks = [];
    const depthInfo = [];
    for (let depth = MIN_DEPTH; depth <= maxDepth; depth += 2) {
        const iterations = Math.pow(2, maxDepth - depth + MIN_DEPTH);
        depthInfo.push([depth, iterations]);
        const chunks = Math.min(iterations, cpu * 4);
        const base = Math.floor(iterations / chunks);
        const extra = iterations % chunks;
        for (let k = 0; k < chunks; k++) {
            const count = base + (k < extra ? 1 : 0);
            if (count > 0) tasks.push({ depth: depth, count: count });
        }
    }

    const sums = new Map();
    for (const [depth] of depthInfo) sums.set(depth, 0);

    const nWorkers = Math.min(cpu, Math.max(1, tasks.length));
    let nextTask = 0;
    let exited = 0;
    await new Promise((resolve, reject) => {
        for (let i = 0; i < nWorkers; i++) {
            const worker = new Worker(__filename);
            const sendNext = () => {
                if (nextTask < tasks.length) worker.postMessage(tasks[nextTask++]);
                else worker.postMessage(null);
            };
            worker.on('message', (msg) => {
                sums.set(msg.depth, sums.get(msg.depth) + msg.sum);
                sendNext();
            });
            worker.on('error', reject);
            worker.on('exit', () => {
                exited++;
                if (exited === nWorkers) resolve();
            });
            sendNext();
        }
    });

    for (const [depth, iterations] of depthInfo) {
        lines.push(`${iterations}\t trees of depth ${depth}\t check: ${sums.get(depth)}`);
    }
    lines.push(`long lived tree of depth ${maxDepth}\t check: ${longOps.checkTree(longRoot, maxDepth)}`);
    process.stdout.write(lines.join('\n') + '\n');
}
