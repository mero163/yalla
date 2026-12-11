"""grammar.py - The Yalla grammar as plain data (book ch. 5).

Same format as the example project: {non-terminal: [production, ...]}, where a
production is a list of symbols. Upper-case names are terminals = token types
produced by lexer.py. "ε" means the empty string.
"""

START = "program"

GRAMMAR = {
    "program":     [["stmts"]],
    "stmts":       [["stmt", "stmts"], ["ε"]],
    "stmt":        [["decl"], ["assign"], ["say"], ["when"], ["from"], ["repeat"]],
    "decl":        [["declkw", "ID", "ASSIGN", "expr"]],
    "declkw":      [["LET"], ["FIXED"]],
    "assign":      [["ID", "ASSIGN", "expr"]],
    "say":         [["SAY", "expr"]],
    "when":        [["WHEN", "LPAREN", "cond", "RPAREN", "block", "otherwise_p"]],
    "otherwise_p": [["OTHERWISE", "block"], ["ε"]],
    "from":        [["FROM", "ID", "ASSIGN", "expr", "TO", "expr", "block"]],
    "repeat":      [["REPEAT", "expr", "TIMES", "block"]],
    "block":       [["LBRACE", "stmts", "RBRACE"]],
    "cond":        [["expr", "RELOP", "expr"]],
    "expr":        [["term", "expr_t"]],
    "expr_t":      [["PLUS", "term", "expr_t"], ["MINUS", "term", "expr_t"], ["ε"]],
    "term":        [["factor", "term_t"]],
    "term_t":      [["STAR", "factor", "term_t"], ["SLASH", "factor", "term_t"], ["ε"]],
    "factor":      [["NUMBER"], ["STRING"], ["ID"], ["LPAREN", "expr", "RPAREN"]],
}
