"""compiler.py - runs the whole pipeline: lexer -> parser -> semantic -> reports.

    python compiler.py samples/ok.yl
    python compiler.py samples/errors.yl --table tree
    python compiler.py mycode.yl --all        # grammar + tokens + symbol table + FIRST/FOLLOW
"""
import argparse, sys
from lexer import tokenize
from parser import parse
from semantic import analyze
from report import cross_reference, table_comparison
from grammar import GRAMMAR, START
from first_follow import compute_first, compute_follow, build_ll1_table


def _set(s):
    return "{ " + ", ".join(sorted(s, key=lambda x: (x == "ε", x == "$", x))) + " }"


def print_grammar():
    print("GRAMMAR  (start = " + START + ")")
    n = 0
    for a, prods in GRAMMAR.items():
        for p in prods:
            n += 1
            print(f"  {n:>2}  {a} -> {' '.join(p)}")


def print_first_follow():
    first = compute_first(GRAMMAR)
    follow = compute_follow(GRAMMAR, first, START)
    table, conflicts = build_ll1_table(GRAMMAR, first, follow)
    print("FIRST and FOLLOW")
    print(f"  {'Non-terminal':<13} {'FIRST':<48} FOLLOW")
    for a in GRAMMAR:
        print(f"  {a:<13} {_set(first[a]):<48} {_set(follow[a])}")
    print()
    print(f"LL(1) table: {len(table)} cells, {len(conflicts)} conflicts"
          + (" -> the grammar is LL(1)" if not conflicts else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default="source.txt", help="the source file (default: source.txt)")
    ap.add_argument("--table", choices=["unordered", "ordered", "tree", "hash"], default="hash")
    ap.add_argument("--hash-size", type=int, default=7)
    ap.add_argument("--tokens", action="store_true", help="also print the token list")
    ap.add_argument("--tree", action="store_true", help="also print the parse tree")
    ap.add_argument("--grammar", action="store_true", help="also print the grammar")
    ap.add_argument("--first-follow", action="store_true", help="also print FIRST and FOLLOW")
    ap.add_argument("--all", action="store_true", help="grammar + tokens + symbol table + FIRST/FOLLOW")
    a = ap.parse_args()
    if len(sys.argv) == 1:                      # just "python compiler.py": read source.txt, show everything
        a.all = True
    if a.all:
        a.grammar = a.tokens = a.first_follow = True

    source = open(a.file, encoding="utf-8").read()
    tokens, lex_errors = tokenize(source)
    tree, syn_errors = parse(tokens)
    findings = lex_errors + syn_errors

    if a.grammar:
        print_grammar()
        print()
    if a.tokens:
        real = [t for t in tokens if t.type != "EOF"]
        print("TOKENS  <lexeme, token>")
        for t in real:
            print(f"  line {t.line:>3}   <{t.lexeme}, {t.type}>")
        print(f"  Total number of tokens = {len(real)}")
        print()
    if a.tree:
        print("PARSE TREE"); print(tree.pretty())

    analyzer = None
    if not findings:                              # semantic checks need a clean tree
        analyzer, sem = analyze(tree, a.table, a.hash_size)
        findings += sem
        print(f"\nCROSS-REFERENCE TABLE  (symbol table type: {a.table})")
        print(cross_reference(analyzer))
        print("\nSYMBOL TABLE TYPES COMPARED")
        print(table_comparison(analyzer))
    else:
        print("\n(semantic analysis skipped: fix the lexical/syntax errors first)")

    print(f"\nMESSAGES ({len(findings)})")
    for kind, line, msg in sorted(findings, key=lambda f: f[1]):
        print(f"  line {line:>3}  {kind:<9} {msg}")
    if not findings:
        print("  none")
    if a.first_follow:
        print()
        print_first_follow()


if __name__ == "__main__":
    main()
