"""lexer.py - Lexical analysis for Yalla (book ch. 3).  PART 1: token definitions."""
from dataclasses import dataclass


@dataclass
class Token:
    type: str      # the token class, e.g. "ID", "NUMBER", "LET"
    lexeme: str    # the exact text from the source, e.g. "price"
    line: int      # line number, used by error messages
    col: int = 0   # column (1-based), used by the interface to highlight


# An identifier that matches one of these words becomes a keyword token instead.
KEYWORDS = {
    "let": "LET", "fixed": "FIXED", "say": "SAY",
    "when": "WHEN", "otherwise": "OTHERWISE",
    "from": "FROM", "to": "TO", "repeat": "REPEAT", "times": "TIMES",
}

# (name, regex). ORDER MATTERS: the first pattern that matches wins.
TOKEN_SPEC = [
    ("COMMENT_MULTI",  r"SMS\{[\s\S]*?\}SMS"),    # SMS{ ... }SMS
    ("BAD_COMMENT",    r"SMS\{"),                 # SMS{ with no closing }SMS
    ("COMMENT",        r"SMS(?![A-Za-z0-9_{])[^\n]*"),  # SMS ... end of line
    ("NUMBER",         r"\d+(?:\.\d+)?"),         # 10  2.5
    ("STRING",         r'"[^"\n]*"'),            # "hello"
    ("BAD_STRING",     r'"[^"\n]*'),             # opening " never closed
    ("ID",             r"[A-Za-z][A-Za-z0-9_]*"),
    ("RELOP",          r">=|<=|\?=|!=|>|<"),      # longer ones first
    ("ASSIGN",         r"="),
    ("PLUS",           r"\+"),
    ("MINUS",          r"-"),
    ("STAR",           r"\*"),
    ("SLASH",          r"/"),
    ("LPAREN",         r"\("),
    ("RPAREN",         r"\)"),
    ("LBRACE",         r"\{"),
    ("RBRACE",         r"\}"),
    ("NEWLINE",        r"\n"),
    ("SKIP",           r"[ \t\r]+"),
    ("MISMATCH",       r"."),                     # anything else = lexical error
]


# ---------------------------------------------------------------------------
# PART 2: the scanner
# ---------------------------------------------------------------------------
import re

# Join all patterns into ONE regex. "(?P<NAME>pattern)" labels each alternative,
# so after a match, m.lastgroup tells us which pattern matched.
MASTER = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_SPEC))


def tokenize(source):
    """Return (tokens, errors). errors is a list of (type, line, message)."""
    tokens, errors = [], []
    line, line_start = 1, 0

    for m in MASTER.finditer(source):
        kind, text = m.lastgroup, m.group()

        if kind == "NEWLINE":
            line += 1
            line_start = m.end()
        elif kind in ("SKIP", "COMMENT"):
            pass                                   # whitespace and comments are discarded
        elif kind == "COMMENT_MULTI":
            line += text.count("\n")               # keep line numbers correct
            line_start = m.start() + text.rfind("\n") + 1
        elif kind == "BAD_COMMENT":
            errors.append(("Lexical", line, "comment 'SMS{' is never closed with '}SMS'"))
            break                                  # the rest of the file is inside the comment
        elif kind == "BAD_STRING":
            errors.append(("Lexical", line, "string is missing its closing quote"))
        elif kind == "MISMATCH":
            errors.append(("Lexical", line, f"unknown character {text!r}"))
        else:
            if kind == "ID" and text in KEYWORDS:  # keyword check (rule 2)
                kind = KEYWORDS[text]
            tokens.append(Token(kind, text, line, m.start() - line_start + 1))

    tokens.append(Token("EOF", "", line))          # marks the end for the parser
    return tokens, errors


if __name__ == "__main__":
    import sys
    toks, errs = tokenize(open(sys.argv[1], encoding="utf-8").read())
    for t in toks:
        print(f"{t.line:>3}  {t.type:<10} {t.lexeme!r}")
    for e in errs:
        print("ERROR", *e)
