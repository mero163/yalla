# Yalla Compiler

A compiler front end for **Yalla**, a small language we designed (English keywords, sentence-like
statements). It follows the course book (Compiler Design, Dr. Heba El Hadidi): lexical analysis,
symbol table, syntax analysis, error handling. Pure Python 3 standard library, no installs.

```
let price = 10
fixed tax = 2
let total = price + tax

when (total > 5) {
    say "big"
} otherwise {
    say "small"
}

from i = 1 to 3 { say i }
repeat 2 times { say "hi" }
```

Full language definition: [spec.md](spec.md).

## Live site

https://mero163.github.io/yalla/ runs the same interface online with no server: the compiler's Python files
run inside the browser (Pyodide). GitHub Pages serves it from `docs/`. After changing the code, run
`python build_online.py`, then commit and push.

## Works offline

Everything is on this computer: Python standard library only, and the page's video and fonts are in
`ui/static/`. No internet is needed. Double-click `run_website.bat` (or run `python server.py`) and the
browser opens http://localhost:8000.

## Run it

```
python server.py                          # error interface at http://localhost:8000 (or double-click run_website.bat)
python compiler.py samples/ok.yl          # terminal version
python compiler.py samples/semantic_errors.yl --table tree --hash-size 5
python compiler.py samples/ok.yl --tokens --tree
python -m unittest discover -s tests      # 21 tests
```

`--table` picks the symbol table type the compiler really uses: `unordered`, `ordered`, `tree`, `hash`.

## Pipeline

```
source text -> Lexer -> tokens -> Parser -> parse tree -> Semantic analyzer -> reports
                 |                  |                          |
                 +------------- error handler (4 types) -------+      symbol table (scopes) used by semantic
```

| Phase | File | What it does | Book |
| --- | --- | --- | --- |
| Lexical | `lexer.py` | One regex per token class, joined into one. Longest match, keywords checked after identifiers, comments dropped, line and column tracked. Bad characters, unclosed strings and unclosed comments are reported and scanning continues. | ch. 3 |
| Grammar | `grammar.py` | The grammar as data (plain CFG, no EBNF). | ch. 5 |
| FIRST / FOLLOW | `first_follow.py` | Fixed-point computation, LL(1) table, conflict detection. Our grammar has 0 conflicts, so it is LL(1). | ch. 5 |
| Syntax | `parser.py` | Recursive descent, one function per non-terminal, one token of look-ahead, no backtracking. Panic-mode recovery, so one run reports several errors. | ch. 3, 5 |
| Symbol table | `symbol_table.py` | The four table types and a scope manager (enter scope, exit scope, lookup from inner to outer). | ch. 4 |
| Semantic | `semantic.py` | Declared-before-use, redeclaration, `fixed`, types, constant folding for division by zero, unused-variable warning. | ch. 3, 4 |
| Reports | `report.py` | Cross-reference table in the book's layout; comparison of the four table types. | ch. 4 |

## Symbol table

Each row has the book's six attributes: name, object address, type and size, dimension, line declared,
lines referenced. Extras: kind (`let`, `fixed`, `loop`), scope, order of declaration.
Sizes: `num` = 4 bytes, `text` = 1 byte per character. Dimension is always 0 (no arrays yet).
Addresses are assigned in declaration order.

| Type | Insert | Search | Measured against the book |
| --- | --- | --- | --- |
| Unordered | append, no comparison | linear scan | ASL = (n+1)/2, matches exactly |
| Ordered | binary search for the place | binary search | about log2(n+1) |
| Binary tree | go left if smaller, right otherwise | same path | about log2(n+1), worse if names arrive sorted |
| Hash | bucket = (length + ASCII of first letter) % hash_max, chain on collision | bucket chain | about 1 + load/2 |

The "Table types" tab (and `table_comparison` in `report.py`) builds the same scopes with all four types and
shows insertion cost and average search length, measured and theoretical.
A test checks that all four types give identical compiler messages for the same program.

## Errors (book ch. 3, p. 57)

| Type | Examples |
| --- | --- |
| Lexical | `@`, a lone `?`, `"unclosed`, `SMS{` never closed |
| Syntax | missing `}`, `let = 5`, `when (x > 1 {`, stray `}` |
| Semantic | undeclared name, same name twice in one scope, changing `fixed` or a loop variable, `num + text`, comparing different types |
| Runtime | division by a constant zero, including `10 / (5 - 5)` |
| Warning | variable declared but never read |

Semantic analysis runs only when the program has no lexical or syntax errors, because it needs a complete tree.

## Interface

`ui/index.html` is one page that `server.py` serves (`/api/compile`, `/api/samples`, `/api/grammar`). It recompiles while you type and shows:
the code with colored error lines, the error counters, messages (click to jump to the line), tokens, the
cross-reference table (click a variable to highlight it in the code), the table-type comparison, the parse tree,
the grammar, FIRST & FOLLOW and the LL(1) table.

## Files

```
spec.md            language definition
lexer.py           tokens
grammar.py         grammar data
first_follow.py    FIRST, FOLLOW, LL(1) table
parser.py          parse tree
symbol_table.py    four table types + scopes
semantic.py        semantic checks
report.py          cross-reference and comparison tables
compiler.py        command line
api.py, server.py  interface backend
ui/                interface (index.html, static/ video and fonts)
run_website.bat    starts server.py on Windows
upload_github.bat  uploads this folder to GitHub
build_online.py    builds docs/ (the online site)
docs/              the online site for GitHub Pages (generated)
report/            project report (HTML and PDF)
tests/             21 tests for every phase
samples/           ok.yl, demo.yl and one file per error type
```

## Known limits (version 1)

No functions, arrays, `while`, input, `int`/`float` split, intermediate code, optimization or code generation.
Error messages inside a block can cascade after a missing `)` (normal for panic mode).
