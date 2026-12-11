"""first_follow.py - FIRST, FOLLOW and the LL(1) table (book ch. 5)."""

EPS, END = "ε", "$"


def first_of_seq(seq, first, grammar):
    """FIRST of a sequence of symbols (rule 3 of the book)."""
    out = set()
    for sym in seq:
        f = first[sym] if sym in grammar else {sym}      # terminal: FIRST = itself
        out |= f - {EPS}
        if EPS not in f:
            return out
    out.add(EPS)                                         # every symbol can vanish
    return out


def compute_first(grammar):
    first = {nt: set() for nt in grammar}
    changed = True
    while changed:                                       # repeat until nothing grows
        changed = False
        for nt, prods in grammar.items():
            for prod in prods:
                new = first_of_seq(prod, first, grammar)
                if not new <= first[nt]:
                    first[nt] |= new
                    changed = True
    return first


def compute_follow(grammar, first, start):
    follow = {nt: set() for nt in grammar}
    follow[start].add(END)
    changed = True
    while changed:
        changed = False
        for nt, prods in grammar.items():
            for prod in prods:
                for i, sym in enumerate(prod):
                    if sym not in grammar:
                        continue
                    rest = first_of_seq(prod[i + 1:], first, grammar)
                    new = rest - {EPS}                   # what can come right after sym
                    if EPS in rest:
                        new |= follow[nt]                # sym can end the production
                    if not new <= follow[sym]:
                        follow[sym] |= new
                        changed = True
    return follow


def build_ll1_table(grammar, first, follow):
    """table[(non-terminal, terminal)] = production. Also returns conflicts."""
    table, conflicts = {}, []
    for nt, prods in grammar.items():
        for prod in prods:
            f = first_of_seq(prod, first, grammar)
            targets = f - {EPS}
            if EPS in f:
                targets |= follow[nt]
            for t in targets:
                if (nt, t) in table and table[(nt, t)] != prod:
                    conflicts.append((nt, t, table[(nt, t)], prod))
                table[(nt, t)] = prod
    return table, conflicts


if __name__ == "__main__":
    from grammar import GRAMMAR, START
    first = compute_first(GRAMMAR)
    follow = compute_follow(GRAMMAR, first, START)
    print("FIRST")
    for nt in GRAMMAR:
        print(f"  {nt:<12} {{{', '.join(sorted(first[nt]))}}}")
    print("FOLLOW")
    for nt in GRAMMAR:
        print(f"  {nt:<12} {{{', '.join(sorted(follow[nt]))}}}")
    table, conflicts = build_ll1_table(GRAMMAR, first, follow)
    print(f"\nLL(1) table cells: {len(table)}   conflicts: {len(conflicts)}")
    for c in conflicts:
        print("  CONFLICT", c)
