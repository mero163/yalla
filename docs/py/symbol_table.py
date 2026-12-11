"""symbol_table.py - Symbol tables for Yalla (book ch. 4).

Two layers:
  1) FOUR table types with the same interface: Unordered, Ordered, BinaryTree, Hash.
  2) ScopeManager: a stack of tables (enter_scope / exit_scope / declare / lookup).
     Each scope owns one table of the type you pick, e.g. ScopeManager("hash").
"""
import math
from dataclasses import dataclass, field

TYPE_SIZE = {"num": 4}              # bytes. A text value uses 1 byte per character.


@dataclass
class Symbol:
    """One row of the table = the book's six attributes (p. 62), plus a few extras."""
    name: str                       # 1. variable name
    type: str                       # 3. type: "num" or "text"
    size: int                       # 3. size in bytes (book: type determines size)
    address: int                    # 2. object address
    line_declared: int              # 5. line where it was declared
    dim: int = 0                    # 4. dimension (Yalla has no arrays, so always 0)
    lines_ref: list = field(default_factory=list)   # 6. lines where it is used (cross-reference)
    kind: str = "let"               # let | fixed | loop
    scope: str = "global"
    counter: int = 0                # order of declaration (1, 2, 3 ...)
    reads: int = 0                  # for the "declared but never read" warning
    writes: int = 0
    occ: list = field(default_factory=list)   # (line, col, 'decl'|'read'|'write') for the interface

    def add_ref(self, line):
        if line != self.line_declared and line not in self.lines_ref:
            self.lines_ref.append(line)


# ---------------------------------------------------------------- base class
class Table:
    title = "table"

    def __init__(self):
        self.insert_cmp = 0         # comparisons spent on insertion
        self.lookup_cmp = 0         # comparisons spent on lookups

    def lookup(self, name):
        sym, path = self.search(name)
        self.lookup_cmp += len(path)
        return sym

    def asl_measured(self):
        """Average search length: look up every entry once and average the comparisons."""
        es = self.entries()
        return sum(len(self.search(s.name)[1]) for s in es) / len(es) if es else 0.0


# ---------------------------------------------------------------- 1) Unordered
class UnorderedTable(Table):
    title = "Unordered"

    def __init__(self):
        super().__init__()
        self.items = []

    def insert(self, sym):
        self.items.append(sym)                  # no comparison at all
    def search(self, name):
        path = []
        for s in self.items:                    # linear scan from the start
            path.append(s.name)
            if s.name == name:
                return s, path
        return None, path
    def entries(self):
        return list(self.items)
    def asl_theory(self):
        return (len(self.items) + 1) / 2        # the book's formula: ASL = (n+1)/2


# ---------------------------------------------------------------- 2) Ordered
class OrderedTable(Table):
    title = "Ordered"

    def __init__(self):
        super().__init__()
        self.items = []                         # always sorted by name

    def _find(self, name):
        lo, hi, path = 0, len(self.items), []
        while lo < hi:                          # binary search
            mid = (lo + hi) // 2
            path.append(self.items[mid].name)
            if self.items[mid].name == name:
                return mid, path, True
            if name < self.items[mid].name:
                hi = mid
            else:
                lo = mid + 1
        return lo, path, False

    def insert(self, sym):
        pos, path, _ = self._find(sym.name)     # inserting needs a search for the place
        self.insert_cmp += len(path)
        self.items.insert(pos, sym)
    def search(self, name):
        pos, path, found = self._find(name)
        return (self.items[pos] if found else None), path
    def entries(self):
        return list(self.items)
    def asl_theory(self):
        return math.log2(len(self.items) + 1) if self.items else 0


# ---------------------------------------------------------------- 3) Binary tree
class _Node:
    def __init__(self, sym):
        self.sym, self.left, self.right = sym, None, None


class BinaryTreeTable(Table):
    title = "Binary Tree"

    def __init__(self):
        super().__init__()
        self.root = None

    def insert(self, sym):
        node = _Node(sym)
        if self.root is None:
            self.root = node
            return
        cur = self.root
        while True:                             # go left if smaller, right otherwise
            self.insert_cmp += 1
            side = "left" if sym.name < cur.sym.name else "right"
            nxt = getattr(cur, side)
            if nxt is None:
                setattr(cur, side, node)
                return
            cur = nxt

    def search(self, name):
        cur, path = self.root, []
        while cur:
            path.append(cur.sym.name)
            if name == cur.sym.name:
                return cur.sym, path
            cur = cur.left if name < cur.sym.name else cur.right
        return None, path

    def entries(self):                          # in-order walk = alphabetical order
        out = []
        def walk(n):
            if n:
                walk(n.left); out.append(n.sym); walk(n.right)
        walk(self.root)
        return out

    def asl_theory(self):
        n = len(self.entries())
        return math.log2(n + 1) if n else 0

    def render(self):
        lines = []
        def walk(n, indent, tag):
            lines.append(f"{indent}{tag}{n.sym.name}")
            for t, c in (("L: ", n.left), ("R: ", n.right)):
                if c:
                    walk(c, indent + "    ", t)
        if self.root:
            walk(self.root, "", "")
        return "\n".join(lines)


# ---------------------------------------------------------------- 4) Hash
class HashTable(Table):
    title = "Hash"

    def __init__(self, hash_max=7):
        super().__init__()
        self.hash_max = max(1, int(hash_max))
        self.buckets = [[] for _ in range(self.hash_max)]

    def hash(self, name):
        """The book's function: (length of name + ASCII of first letter) % hash_max."""
        return (len(name) + ord(name[0])) % self.hash_max

    def insert(self, sym):
        self.buckets[self.hash(sym.name)].append(sym)   # collisions chain at the end
    def search(self, name):
        path = []
        for s in self.buckets[self.hash(name)]:
            path.append(s.name)
            if s.name == name:
                return s, path
        return None, path
    def entries(self):
        return [s for b in self.buckets for s in b]
    def asl_theory(self):
        n = len(self.entries())
        return 1 + (n / self.hash_max) / 2 if n else 0


TABLE_KINDS = {"unordered": UnorderedTable, "ordered": OrderedTable,
               "tree": BinaryTreeTable, "hash": HashTable}


def make_table(kind, hash_max=7):
    return HashTable(hash_max) if kind == "hash" else TABLE_KINDS[kind]()


# ---------------------------------------------------------------- scopes
class ScopeManager:
    """Static scoping (book ch. 4): enter_scope / exit_scope, lookup from inner to outer."""

    def __init__(self, kind="hash", hash_max=7):
        self.kind, self.hash_max = kind, hash_max
        self.stack = []                         # [(scope name, table)]
        self.all_symbols = []                   # every symbol ever declared, in order
        self.scopes_seen = []                   # [(scope name, table)] kept after exit_scope
        self.next_address = 0
        self.enter_scope("global")

    def enter_scope(self, name):
        table = make_table(self.kind, self.hash_max)
        self.stack.append((name, table))
        self.scopes_seen.append((name, table))

    def exit_scope(self):
        self.stack.pop()

    @property
    def scope_name(self):
        return self.stack[-1][0]

    def declare(self, name, type_, size, line, kind="let", col=0):
        """Returns the new Symbol, or None if the name already exists in THIS scope."""
        table = self.stack[-1][1]
        if table.lookup(name):
            return None
        sym = Symbol(name, type_, size, self.next_address, line, kind=kind,
                     scope=self.scope_name, counter=len(self.all_symbols) + 1)
        self.next_address += size
        sym.occ.append((line, col, "decl"))
        table.insert(sym)
        self.all_symbols.append(sym)
        return sym

    def lookup(self, name):
        """Search the current scope first, then the outer ones. None = undeclared."""
        for _, table in reversed(self.stack):
            sym = table.lookup(name)
            if sym:
                return sym
        return None

    def compare_all_kinds(self):
        """Build the SAME scopes again with each of the 4 table types and report the cost."""
        report = {}
        for kind in TABLE_KINDS:
            ins = asl = th = 0.0
            n = 0
            for _, t in self.scopes_seen:
                copy = make_table(kind, self.hash_max)
                for s in sorted(t.entries(), key=lambda x: x.counter):   # original order
                    copy.insert(s)
                k = len(copy.entries())
                ins += copy.insert_cmp
                asl += copy.asl_measured() * k
                th += copy.asl_theory() * k
                n += k
            report[kind] = {"symbols": n, "insert_cmp": int(ins),
                            "asl_measured": round(asl / n, 2) if n else 0,
                            "asl_theory": round(th / n, 2) if n else 0}
        return report
