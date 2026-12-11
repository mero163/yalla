"""api.py - one function that runs the whole compiler and returns plain data (used by server.py and by the page in the browser)."""
from lexer import tokenize
from parser import parse
from semantic import analyze
from grammar import GRAMMAR, START
from first_follow import compute_first, compute_follow, build_ll1_table

PHASES = ["Lexical", "Syntax", "Semantic", "Runtime"]      # the book's four error types (p. 57)


def compile_source(source, table="hash", hash_size=7):
    tokens, lex = tokenize(source)
    tree, syn = parse(tokens)
    findings = lex + syn
    out = {"tokens": [[t.line, t.col, t.type, t.lexeme] for t in tokens],
           "tree": tree.pretty(), "symbols": [], "undeclared": [], "compare": {}, "skipped": False}

    if findings:
        out["skipped"] = True                              # semantic analysis needs a clean tree
    else:
        a, sem = analyze(tree, table, hash_size)
        findings += sem
        out["symbols"] = [{"counter": s.counter, "name": s.name, "address": s.address, "type": s.type,
                           "dim": s.dim, "line_declared": s.line_declared, "lines_ref": sorted(s.lines_ref),
                           "size": s.size, "scope": s.scope, "kind": s.kind, "occ": s.occ}
                          for s in a.scopes.all_symbols]
        n = len(out["symbols"])
        out["undeclared"] = [{"counter": n + i + 1, "name": name, "lines": sorted(set(lines)),
                              "occ": [(l, c, "read") for l, c in a.undeclared_pos.get(name, [])]}
                             for i, (name, lines) in enumerate(sorted(a.undeclared.items()))]
        out["compare"] = a.scopes.compare_all_kinds()
        out["hash_max"] = hash_size

    out["messages"] = [{"type": k, "line": l, "message": m} for k, l, m in sorted(findings, key=lambda f: f[1])]
    out["counts"] = {p: sum(1 for k, _, _ in findings if k == p) for p in PHASES + ["Warning"]}
    return out


def grammar_info():
    """the grammar, FIRST, FOLLOW and the LL(1) table, straight from grammar.py / first_follow.py"""
    first = compute_first(GRAMMAR)
    follow = compute_follow(GRAMMAR, first, START)
    table, conflicts = build_ll1_table(GRAMMAR, first, follow)
    prods = [[a, p] for a, ps in GRAMMAR.items() for p in ps]
    num = {(a, tuple(p)): i + 1 for i, (a, p) in enumerate(prods)}
    terms = sorted({t for (_, t) in table}, key=lambda t: (t == "$", t))
    order = lambda s: sorted(s, key=lambda x: (x == "ε", x == "$", x))
    return {"start": START, "productions": prods,
            "first": {a: order(first[a]) for a in GRAMMAR}, "follow": {a: order(follow[a]) for a in GRAMMAR},
            "terminals": terms, "table": [[a, t, num[(a, tuple(p))]] for (a, t), p in table.items()],
            "conflicts": len(conflicts)}
