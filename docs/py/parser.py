"""parser.py - Syntax analysis for Yalla (book ch. 5).

Recursive descent, predictive (no backtracking): one function per non-terminal
of grammar.py, and ONE token of look-ahead decides which production to use.
That works because first_follow.py proved the grammar is LL(1).
"""
from grammar import GRAMMAR, START
from first_follow import compute_first
from lexer import Token

FIRST = compute_first(GRAMMAR)
STMT_START = FIRST["stmt"]                     # tokens that can begin a statement

SHOW = {"ASSIGN": "'='", "LPAREN": "'('", "RPAREN": "')'", "LBRACE": "'{'",
        "RBRACE": "'}'", "PLUS": "'+'", "MINUS": "'-'", "STAR": "'*'",
        "SLASH": "'/'", "EOF": "end of file", "ID": "a name", "NUMBER": "a number",
        "STRING": "a string", "RELOP": "a comparison (> < >= <= ?= !=)"}


def show(tok_type):
    return SHOW.get(tok_type, tok_type.lower())


class Node:
    """A parse-tree node. Inner nodes have children; leaves carry a token."""
    def __init__(self, name, children=None, token=None):
        self.name, self.children, self.token = name, children or [], token

    def label(self):
        return f"{self.name} {self.token.lexeme!r}" if self.token else self.name

    def pretty(self, indent=""):
        lines = [indent + self.label()]
        for c in self.children:
            lines.append(c.pretty(indent + "    "))
        return "\n".join(lines)


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos, self.errors = tokens, 0, []
        self.last_error_line = None

    # ---- helpers -------------------------------------------------------
    @property
    def tok(self):
        return self.tokens[self.pos]

    def advance(self):
        t = self.tok
        if t.type != "EOF":
            self.pos += 1
        return t

    def fail(self, message, at_prev=False):
        """Record a syntax error (one per line) and unwind to the recovery point.
        at_prev=True: something is MISSING, so blame the end of the previous token's line
        when the unexpected token sits on a later line (e.g. 'say 1 +' then a new line)."""
        line = self.tok.line
        prev = self.tokens[self.pos - 1].line if self.pos > 0 else line
        if self.pos > 0 and (self.tok.type == "EOF" or (at_prev and line > prev)):
            line = prev
        if line != self.last_error_line:
            self.errors.append(("Syntax", line, message))
            self.last_error_line = line
        raise ParseError(message)

    def expect(self, ttype, what=None):
        if self.tok.type == ttype:
            return Node(ttype, token=self.advance())
        found = show(self.tok.type)
        self.fail(f"expected {what or show(ttype)} but found {found}", at_prev=True)

    def synchronize(self):
        """Panic mode (book ch. 3): skip tokens until a safe place to restart."""
        while self.tok.type not in STMT_START and self.tok.type not in ("RBRACE", "EOF"):
            self.advance()

    # ---- grammar: one method per non-terminal --------------------------
    def parse_program(self):
        root = Node("program")
        while self.tok.type != "EOF":
            self.parse_stmts(root)
            if self.tok.type == "RBRACE":          # a '}' with no matching '{'
                try:
                    self.fail("unexpected '}' (no block is open)")
                except ParseError:
                    self.advance()
        return root

    def parse_stmts(self, parent):
        """stmts -> stmt stmts | ε   (written as a loop)."""
        while self.tok.type not in ("RBRACE", "EOF"):
            start = self.pos
            try:
                parent.children.append(self.parse_stmt())
            except ParseError:
                self.synchronize()
                if self.pos == start:              # guarantee progress, never loop forever
                    self.advance()

    def parse_stmt(self):
        t = self.tok.type
        if t in ("LET", "FIXED"): return self.parse_decl()
        if t == "ID":             return self.parse_assign()
        if t == "SAY":            return self.parse_say()
        if t == "WHEN":           return self.parse_when()
        if t == "FROM":           return self.parse_from()
        if t == "REPEAT":         return self.parse_repeat()
        self.fail(f"expected a statement but found {show(t)}")

    def parse_decl(self):
        n = Node("decl")
        n.children.append(Node(self.tok.type, token=self.advance()))     # let / fixed
        n.children.append(self.expect("ID", "a variable name"))
        self.expect("ASSIGN")
        n.children.append(self.parse_expr())
        return n

    def parse_assign(self):
        n = Node("assign", [Node("ID", token=self.advance())])
        self.expect("ASSIGN")
        n.children.append(self.parse_expr())
        return n

    def parse_say(self):
        self.advance()
        return Node("say", [self.parse_expr()])

    def parse_when(self):
        self.advance()
        n = Node("when")
        self.expect("LPAREN")
        n.children.append(self.parse_cond())
        self.expect("RPAREN")
        n.children.append(self.parse_block())
        if self.tok.type == "OTHERWISE":           # otherwise_p -> OTHERWISE block | ε
            self.advance()
            n.children.append(Node("otherwise", [self.parse_block()]))
        return n

    def parse_from(self):
        self.advance()
        n = Node("from", [self.expect("ID", "a loop variable name")])
        self.expect("ASSIGN")
        n.children.append(self.parse_expr())
        self.expect("TO")
        n.children.append(self.parse_expr())
        n.children.append(self.parse_block())
        return n

    def parse_repeat(self):
        self.advance()
        n = Node("repeat", [self.parse_expr()])
        self.expect("TIMES")
        n.children.append(self.parse_block())
        return n

    def parse_block(self):
        self.expect("LBRACE")
        n = Node("block")
        self.parse_stmts(n)
        self.expect("RBRACE")
        return n

    def parse_cond(self):
        n = Node("cond", [self.parse_expr()])
        n.children.append(self.expect("RELOP"))
        n.children.append(self.parse_expr())
        return n

    # expr -> term (('+'|'-') term)*      the loop replaces expr_t
    def parse_expr(self):
        left = self.parse_term()
        while self.tok.type in ("PLUS", "MINUS"):
            op = Node(self.tok.type, token=self.advance())
            left = Node("expr", [left, op, self.parse_term()])
        return left

    # term -> factor (('*'|'/') factor)*  the loop replaces term_t
    def parse_term(self):
        left = self.parse_factor()
        while self.tok.type in ("STAR", "SLASH"):
            op = Node(self.tok.type, token=self.advance())
            left = Node("term", [left, op, self.parse_factor()])
        return left

    def parse_factor(self):
        t = self.tok.type
        if t in ("NUMBER", "STRING", "ID"):
            return Node(t, token=self.advance())
        if t == "LPAREN":
            self.advance()
            inner = self.parse_expr()
            self.expect("RPAREN")
            return inner
        self.fail(f"expected a value (number, string, name or '(') but found {show(t)}", at_prev=True)


def parse(tokens):
    p = Parser(tokens)
    try:
        tree = p.parse_program()
    except RecursionError:                     # hundreds of nested blocks: report, don't crash
        p.errors.append(("Syntax", p.tok.line, "the program is nested too deeply"))
        tree = Node("program")
    return tree, p.errors


if __name__ == "__main__":
    import sys
    from lexer import tokenize
    toks, lex_errors = tokenize(open(sys.argv[1], encoding="utf-8").read())
    tree, syn_errors = parse(toks)
    print(tree.pretty())
    for e in lex_errors + syn_errors:
        print("ERROR", *e)
