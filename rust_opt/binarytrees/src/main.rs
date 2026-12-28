
// The Computer Language Benchmarks Game
// http://benchmarksgame.alioth.debian.org/
//
// contributed by the Rust Project Developers
// contributed by TeXitoi
// contributed by Cristi Cobzarenco
// contributed by Matt Brubeck
// modified by Tom Kaitchuck
// modified by Volodymyr M. Lisivka
// modified by Ryohei Machida

use rayon::prelude::*;

#[derive(Clone, Copy)]
struct Node {
    left: u32,
    right: u32,
}

// Die untersten drei Ebenen werden ohne Funktionsaufrufe aufgebaut und geprüft,
// so wie GCC es beim C-Programm selbst tut.
macro_rules! level {
    ($build:ident, $check:ident, $sub_build:ident, $sub_check:ident) => {
        #[inline(always)]
        fn $build(nodes: &mut Vec<Node>, depth: i32) -> u32 {
            let idx = nodes.len() as u32;
            nodes.push(Node { left: 0, right: 0 });
            if depth > 0 {
                let right = $sub_build(nodes, depth - 1);
                let left = $sub_build(nodes, depth - 1);
                nodes[idx as usize] = Node { left, right };
            }
            idx
        }

        // Knoten 0 ist die Wurzel, daher bedeutet left == 0 "Blatt".
        #[inline(always)]
        fn $check(nodes: &[Node], idx: u32) -> i32 {
            let node = nodes[idx as usize];
            if node.left != 0 {
                1 + $sub_check(nodes, node.right) + $sub_check(nodes, node.left)
            } else {
                1
            }
        }
    };
}

level!(build1, check1, leaf_build, leaf_check);
level!(build2, check2, build1, check1);
level!(build3, check3, build2, check2);

#[inline(always)]
fn leaf_build(nodes: &mut Vec<Node>, _depth: i32) -> u32 {
    let idx = nodes.len() as u32;
    nodes.push(Node { left: 0, right: 0 });
    idx
}

#[inline(always)]
fn leaf_check(_nodes: &[Node], _idx: u32) -> i32 {
    1
}

fn item_check(nodes: &[Node], idx: u32, depth: i32) -> i32 {
    if depth <= 3 {
        return check3(nodes, idx);
    }
    let node = nodes[idx as usize];
    1 + item_check(nodes, node.right, depth - 1) + item_check(nodes, node.left, depth - 1)
}

fn bottom_up_tree(nodes: &mut Vec<Node>, depth: i32) -> u32 {
    if depth <= 3 {
        return build3(nodes, depth);
    }
    let idx = nodes.len() as u32;
    nodes.push(Node { left: 0, right: 0 });
    let right = bottom_up_tree(nodes, depth - 1);
    let left = bottom_up_tree(nodes, depth - 1);
    nodes[idx as usize] = Node { left, right };
    idx
}

fn node_count(depth: i32) -> usize {
    (1usize << (depth + 1)) - 1
}

fn inner(depth: i32, iterations: i32) -> String {
    let chk: i32 = (0..iterations)
        .into_par_iter()
        .map_init(
            || Vec::with_capacity(node_count(depth)),
            |nodes, _| {
                nodes.clear();
                let root = bottom_up_tree(nodes, depth);
                item_check(nodes, root, depth)
            },
        )
        .sum();
    format!("{}\t trees of depth {}\t check: {}", iterations, depth, chk)
}

fn main() {
    let n = std::env::args().nth(1).and_then(|n| n.parse().ok()).unwrap_or(10);
    let min_depth = 4;
    let max_depth = if min_depth + 2 > n { min_depth + 2 } else { n };

    {
        let depth = max_depth + 1;
        let mut nodes = Vec::with_capacity(node_count(depth));
        let tree = bottom_up_tree(&mut nodes, depth);
        println!(
            "stretch tree of depth {}\t check: {}",
            depth,
            item_check(&nodes, tree, depth)
        );
    }

    let mut long_lived = Vec::with_capacity(node_count(max_depth));
    let long_lived_tree = bottom_up_tree(&mut long_lived, max_depth);

    let messages = (min_depth / 2..=max_depth / 2)
        .into_par_iter()
        .map(|half_depth| {
            let depth = half_depth * 2;
            let iterations = 1 << ((max_depth - depth + min_depth) as u32);
            let res = inner(depth, iterations);
            res
        })
        .collect::<Vec<_>>();

    for message in messages {
        println!("{}", message);
    }

    println!(
        "long lived tree of depth {}\t check: {}",
        max_depth,
        item_check(&long_lived, long_lived_tree, max_depth)
    );
}
    