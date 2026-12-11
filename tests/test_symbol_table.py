import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from symbol_table import *

names = ["frog", "tree", "hill", "bird", "bad", "cat"]

def sym(n, i):
    return Symbol(n, "num", 4, i * 4, 1, counter=i + 1)

# every table type finds every name, and misses an unknown one
for kind in TABLE_KINDS:
    t = make_table(kind, 7)
    for i, n in enumerate(names):
        t.insert(sym(n, i))
    assert all(t.lookup(n).name == n for n in names), kind
    assert t.lookup("zzz") is None, kind
    assert sorted(s.name for s in t.entries()) == sorted(names), kind
    print(f"{t.title:<12} ASL measured={t.asl_measured():.2f}  theory={t.asl_theory():.2f}  insert_cmp={t.insert_cmp}")

# Unordered: measured ASL must equal the book formula (n+1)/2 exactly
u = make_table("unordered"); [u.insert(sym(n, i)) for i, n in enumerate(names)]
assert u.asl_measured() == (len(names) + 1) / 2

# Hash: formula (len + ASCII(first)) % hash_max, collisions chain in insertion order
h = make_table("hash", 7)
assert h.hash("frog") == (4 + ord("f")) % 7
[h.insert(sym(n, i)) for i, n in enumerate(names)]
print("buckets:", [[s.name for s in b] for b in h.buckets])

# Tree shape for this insertion order: frog root; tree right; hill left of tree; bird left of frog ...
t = make_table("tree"); [t.insert(sym(n, i)) for i, n in enumerate(names)]
print(t.render())
assert t.root.sym.name == "frog" and t.root.right.sym.name == "tree"
assert t.root.right.left.sym.name == "hill" and t.root.left.sym.name == "bird"

# Ordered: stays alphabetical
o = make_table("ordered"); [o.insert(sym(n, i)) for i, n in enumerate(names)]
assert [s.name for s in o.entries()] == sorted(names)

# Scopes
for kind in TABLE_KINDS:
    m = ScopeManager(kind)
    a = m.declare("x", "num", 4, 1)
    assert m.declare("x", "num", 4, 2) is None          # same scope twice = refused
    m.enter_scope("block@3")
    inner = m.declare("x", "num", 4, 4)                  # hiding is allowed
    assert m.lookup("x") is inner
    m.exit_scope()
    assert m.lookup("x") is a                            # inner x is gone
    assert m.lookup("nope") is None
    assert [s.address for s in m.all_symbols] == [0, 4]
print(ScopeManager("hash").compare_all_kinds())
print("ALL OK")
