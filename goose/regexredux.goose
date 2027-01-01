import std;
import os;
import regex;

fn count_re(pat: const u8[:], text: const u8[:]) -> i64 {
    let re = regex::compile(pat);
    return regex::count(re, text);
}

fn replace_all(out: u8[>..]&, pat: const u8[:], repl: const u8[:], text: const u8[:]) {
    let re = regex::compile(pat);
    regex::format_replaced(out, re, text) { caps => repl };
}

fn append_count(out: u8[>..]&, pat: const u8[:], n: i64) {
    out.append(pat);
    out.push(' ');
    format(out, n);
    out.push('\n');
}

fn main() {
    var input: u8[>..] = [];
    read_stdin(input);
    let input_len = input.len;

    var seq: u8[>..] = [];
    replace_all(seq, ">.*\n|\n", "", input);
    let seq_len = seq.len;

    var out: u8[>..] = [];
    append_count(out, "agggtaaa|tttaccct", count_re("agggtaaa|tttaccct", seq));
    append_count(out, "[cgt]gggtaaa|tttaccc[acg]", count_re("[cgt]gggtaaa|tttaccc[acg]", seq));
    append_count(out, "a[act]ggtaaa|tttacc[agt]t", count_re("a[act]ggtaaa|tttacc[agt]t", seq));
    append_count(out, "ag[act]gtaaa|tttac[agt]ct", count_re("ag[act]gtaaa|tttac[agt]ct", seq));
    append_count(out, "agg[act]taaa|ttta[agt]cct", count_re("agg[act]taaa|ttta[agt]cct", seq));
    append_count(out, "aggg[acg]aaa|ttt[cgt]ccct", count_re("aggg[acg]aaa|ttt[cgt]ccct", seq));
    append_count(out, "agggt[cgt]aa|tt[acg]accct", count_re("agggt[cgt]aa|tt[acg]accct", seq));
    append_count(out, "agggta[cgt]a|t[acg]taccct", count_re("agggta[cgt]a|t[acg]taccct", seq));
    append_count(out, "agggtaa[cgt]|[acg]ttaccct", count_re("agggtaa[cgt]|[acg]ttaccct", seq));

    var s1: u8[>..] = [];
    replace_all(s1, "tHa[Nt]", "<4>", seq);
    seq.resize(0, 0);
    var s2: u8[>..] = [];
    replace_all(s2, "aND|caN|Ha[DS]|WaS", "<3>", s1);
    s1.resize(0, 0);
    var s3: u8[>..] = [];
    replace_all(s3, "a[NSt]|BY", "<2>", s2);
    s2.resize(0, 0);
    var s4: u8[>..] = [];
    replace_all(s4, "<[^>]*>", "|", s3);
    s3.resize(0, 0);
    var s5: u8[>..] = [];
    replace_all(s5, "\\|[^|][^|]*\\|", "-", s4);
    s4.resize(0, 0);
    let post_len = s5.len;

    out.push('\n');
    format(out, input_len);
    out.push('\n');
    format(out, seq_len);
    out.push('\n');
    format(out, post_len);
    out.push('\n');
    write_stdout(out);
}
