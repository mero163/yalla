"""report.py - the cross-reference table in the book's layout (ch. 4, p. 62-63)."""


def text_table(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    w = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (x + 2) for x in w) + "+"
    fmt = lambda r: "| " + " | ".join(c.ljust(x) for c, x in zip(r, w)) + " |"
    return "\n".join([line, fmt(headers), line, *map(fmt, rows), line])


def cross_reference(analyzer):
    """Counter | Name | Address | Type | Dim | Line declared | Lines referenced | Size | Scope.
    Names used but never declared (the book's variable k) get a row with '-' too."""
    rows = []
    for s in analyzer.scopes.all_symbols:
        rows.append([s.counter, s.name, s.address, s.type, s.dim, s.line_declared,
                     ", ".join(map(str, sorted(s.lines_ref))) or "-", s.size, s.scope])
    n = len(rows)
    for name, lines in sorted(analyzer.undeclared.items()):
        n += 1
        rows.append([n, name, "-", "-", "-", "-", ", ".join(map(str, sorted(set(lines)))), "-", "-"])
    return text_table(["Counter", "Variable name", "Object address", "Type", "Dim",
                       "Line declared", "Line reference", "Size(B)", "Scope"], rows)


def table_comparison(analyzer):
    rep = analyzer.scopes.compare_all_kinds()
    rows = [[k, v["symbols"], v["insert_cmp"], v["asl_measured"], v["asl_theory"]] for k, v in rep.items()]
    return text_table(["Table type", "Symbols", "Insert comparisons", "ASL measured", "ASL theory"], rows)
