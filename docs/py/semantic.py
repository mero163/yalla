"""semantic.py - Semantic analysis for Yalla (book ch. 3 error types + ch. 4 symbol table).

Walks the parse tree once, using ScopeManager for declarations and lookups.
Findings are tuples (kind, line, message) with kind = "Semantic", "Runtime" or "Warning".
"""
from symbol_table import ScopeManager, TYPE_SIZE

ARITH = {"PLUS": "+", "MINUS": "-", "STAR": "*", "SLASH": "/"}
ORDER_OPS = {">", "<", ">=", "<="}           # need num on both sides; ?= and != just need equal types


def first_line(node):
    """Line of the first token inside a node (used to place error messages)."""
    if node.token:
        return node.token.line
    for c in node.children:
        ln = first_line(c)
        if ln:
            return ln
    return 0


class Analyzer:
    def __init__(self, table_kind="hash", hash_max=7):
        self.scopes = ScopeManager(table_kind, hash_max)
        self.findings = []
        self.undeclared = {}                  # name -> [lines]  (shown in the cross-reference)
        self.undeclared_pos = {}              # name -> [(line, col)]  (for highlighting)

    def report(self, kind, line, msg):
        self.findings.append((kind, line, msg))

    # ---- statements ----------------------------------------------------
    def run(self, tree):
        self.stmts(tree.children)
        for s in self.scopes.all_symbols:     # warning: declared but never read
            if s.reads == 0 and s.kind != "loop" and s.type != "unknown":
                self.report("Warning", s.line_declared, f"'{s.name}' is declared but never read")
        return self.findings

    def stmts(self, nodes):
        for n in nodes:
            getattr(self, "s_" + n.name)(n)

    def block(self, node, scope_name, preamble=None):
        self.scopes.enter_scope(scope_name)
        if preamble:
            preamble()
        self.stmts(node.children)
        self.scopes.exit_scope()

    def s_decl(self, n):
        kw, ident, expr = n.children
        t, _, size = self.expr(expr)          # evaluate first: 'let x = x + 1' must fail
        line = ident.token.line
        sym = self.scopes.declare(ident.token.lexeme, t, size, line, kw.token.lexeme, ident.token.col)
        if sym is None:
            old = self.scopes.lookup(ident.token.lexeme)
            self.report("Semantic", line,
                        f"'{ident.token.lexeme}' is already declared in this scope (line {old.line_declared})")

    def s_assign(self, n):
        ident, expr = n.children
        t, _, _ = self.expr(expr)
        name, line = ident.token.lexeme, ident.token.line
        sym = self.scopes.lookup(name)
        if sym is None:
            self.undeclared.setdefault(name, []).append(line)
            self.undeclared_pos.setdefault(name, []).append((line, ident.token.col))
            return self.report("Semantic", line, f"'{name}' is not declared (use 'let {name} = ...' first)")
        sym.add_ref(line)
        sym.occ.append((line, ident.token.col, "write"))
        sym.writes += 1
        if sym.kind == "fixed":
            self.report("Semantic", line, f"'{name}' is fixed and cannot be changed")
        elif sym.kind == "loop":
            self.report("Semantic", line, f"'{name}' is a loop variable and cannot be changed")
        elif "unknown" not in (t, sym.type) and t != sym.type:
            self.report("Semantic", line, f"cannot assign {t} to '{name}' which is {sym.type}")

    def s_say(self, n):
        self.expr(n.children[0])

    def s_when(self, n):
        self.cond(n.children[0])
        line = first_line(n)
        self.block(n.children[1], f"when@{line}")
        if len(n.children) > 2:
            self.block(n.children[2].children[0], f"otherwise@{line}")

    def s_from(self, n):
        ident, lo, hi, body = n.children
        for e, what in ((lo, "start"), (hi, "end")):
            t, _, _ = self.expr(e)
            if t not in ("num", "unknown"):
                self.report("Semantic", first_line(e), f"loop {what} must be a num, not {t}")
        name, line = ident.token.lexeme, ident.token.line
        self.block(body, f"from@{line}",
                   lambda: self.scopes.declare(name, "num", TYPE_SIZE["num"], line, "loop", ident.token.col))

    def s_repeat(self, n):
        count, body = n.children
        t, v, _ = self.expr(count)
        if t not in ("num", "unknown"):
            self.report("Semantic", first_line(count), f"repeat count must be a num, not {t}")
        elif v is not None and v < 0:
            self.report("Runtime", first_line(count), f"repeat count is negative ({v:g})")
        self.block(body, f"repeat@{first_line(n)}")

    # ---- expressions: return (type, constant value or None, size) --------
    def cond(self, n):
        left, op, right = n.children
        lt, _, _ = self.expr(left)
        rt, _, _ = self.expr(right)
        sym, line = op.token.lexeme, op.token.line
        if "unknown" in (lt, rt):
            return
        if sym in ORDER_OPS and not (lt == rt == "num"):
            self.report("Semantic", line, f"'{sym}' compares numbers only, got {lt} and {rt}")
        elif lt != rt:
            self.report("Semantic", line, f"cannot compare {lt} with {rt}")

    def expr(self, n):
        if n.name == "NUMBER":
            return "num", float(n.token.lexeme), TYPE_SIZE["num"]
        if n.name == "STRING":
            return "text", None, max(1, len(n.token.lexeme) - 2)    # minus the two quotes
        if n.name == "ID":
            name, line = n.token.lexeme, n.token.line
            sym = self.scopes.lookup(name)
            if sym is None:
                self.undeclared.setdefault(name, []).append(line)
                self.undeclared_pos.setdefault(name, []).append((line, n.token.col))
                self.report("Semantic", line, f"'{name}' is not declared")
                return "unknown", None, 0
            sym.add_ref(line)
            sym.occ.append((line, n.token.col, "read"))
            sym.reads += 1
            return sym.type, None, sym.size
        # binary node: [left, operator leaf, right]
        left, op, right = n.children
        lt, lv, _ = self.expr(left)
        rt, rv, _ = self.expr(right)
        sym, line = ARITH[op.name], op.token.line
        if "unknown" in (lt, rt):
            return "unknown", None, 0
        if lt != "num" or rt != "num":
            self.report("Semantic", line, f"'{sym}' needs numbers, got {lt} and {rt}")
            return "unknown", None, 0
        if sym == "/" and rv == 0:                                  # book: Runtime error
            self.report("Runtime", line, "division by zero")
            return "num", None, TYPE_SIZE["num"]
        val = None
        if lv is not None and rv is not None:                       # constant folding
            val = {"+": lv + rv, "-": lv - rv, "*": lv * rv, "/": (lv / rv if rv else None)}[sym]
        return "num", val, TYPE_SIZE["num"]


def analyze(tree, table_kind="hash", hash_max=7):
    a = Analyzer(table_kind, hash_max)
    try:
        return a, a.run(tree)
    except RecursionError:                     # hundreds of nested blocks: report, don't crash
        a.report("Semantic", 1, "the program is nested too deeply to analyze")
        return a, a.findings
