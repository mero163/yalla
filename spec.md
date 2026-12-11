# Yalla Language Specification (draft v1)

Working name: **Yalla**. A small language with English keywords and readable, sentence-like statements.
This file is the contract for every later phase (lexer, grammar, parser, symbol table, errors).

## 1. Example program

```
SMS prices (single-line comment)
let price = 10
fixed tax = 2
let total = price + tax

SMS{
  multi-line
  comment
}SMS

when (total > 5) {
    say "big"
} otherwise {
    say "small"
}

when (price ?= 10) {
    say "ten"
}

from i = 1 to 3 {
    say i
}

repeat 2 times {
    say "hi"
}
```

## 2. Lexical rules (feeds the Lexer, book ch. 3)

| Token class | Pattern | Notes |
| --- | --- | --- |
| Keywords | `let fixed say when otherwise from to repeat times` | reserved, cannot be names |
| Identifier | letter, then letters, digits or `_` | case-sensitive |
| Number | digits, optional `.digits` | no sign inside the token; `-` is an operator |
| String | an opening `"`, then any characters except `"` and newline, then a closing `"` | example: `"hello world"`; a missing closing `"` is a lexical error |
| Arithmetic ops | `+ - * /` | |
| Comparison ops | `> < >= <= ?= !=` | `?=` means "is equal?"; a lone `?` is a lexical error |
| Assignment | `=` | |
| Punctuation | `( ) { }` | no `;` in the language |
| Single-line comment | `SMS` then the rest of the line | discarded |
| Multi-line comment | `SMS{` ... `}SMS` | discarded; missing `}SMS` is a lexical error; `SMS` is a reserved word |
| Whitespace | space, tab, newline | discarded, but newlines are counted for line numbers |

## 3. Types and declarations

- Two types: `num` (one numeric type, integer or decimal) and `text`.
- The type comes from the value: `5` and `2.5` are `num`, `"hi"` is `text`.
- `let x = e` declares a variable. `fixed x = e` declares a constant (cannot be reassigned).
- `x = e` assigns to an existing variable. The new value must have the same type.

## 4. Scopes (book ch. 4: enter/exit scope)

- The program is the global scope.
- Every `{ ... }` block opens a new scope, left when the block ends.
- A name is visible from its declaration to the end of its scope, including nested scopes.
- Declaring a name twice in the same scope is an error. An inner scope may reuse an outer name (it hides it).
- The loop variable of `from` belongs to the loop's scope, has type `num`, and cannot be assigned inside the loop.

## 5. Grammar (EBNF, first version)

```
program    -> stmt*
stmt       -> decl | assign | say | when | from | repeat
decl       -> ("let" | "fixed") ID "=" expr
assign     -> ID "=" expr
say        -> "say" expr
when       -> "when" "(" cond ")" block [ "otherwise" block ]
from       -> "from" ID "=" expr "to" expr block
repeat     -> "repeat" expr "times" block
block      -> "{" stmt* "}"
cond       -> expr RELOP expr        (RELOP is one of > < >= <= ?= !=)
expr       -> term ( ("+" | "-") term )*
term       -> factor ( ("*" | "/") factor )*
factor     -> NUMBER | STRING | ID | "(" expr ")"
```

This is EBNF with `*` and `[ ]`. In step 4 we rewrite it as plain CFG rules (no `*`) so FIRST/FOLLOW and the LL(1) table can be computed by hand (book ch. 5).

## 6. Semantic rules

- Using a name that is not declared in a visible scope is an error.
- Assigning to a `fixed` name is an error.
- `+ - * /` need `num` on both sides. `> < >= <=` need `num`. `?=` and `!=` need the same type on both sides.
- `from` bounds and `repeat` count must be `num`.
- Warning: a variable that is declared but never read.

## 7. Errors (book ch. 3, p. 57: four types)

| Type | Examples |
| --- | --- |
| Lexical | unknown character such as `@`; unterminated string |
| Syntax | missing `}`, missing `=` in a declaration, `when` without `( )` |
| Semantic | undeclared name, changing a `fixed`, `num + text`, redeclaration in the same scope |
| Runtime | division by a constant zero (`10 / 0`) |

Every error carries: type, line number, message. After a syntax error the parser skips to the next statement keyword or `}` and continues, so one run can report several errors.

## 8. Out of scope for version 1

Functions, arrays, `while`, input, `int`/`float` split, intermediate code and code generation.
Each can be added later without changing the pieces above.
