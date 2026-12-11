"""Tests for every phase.  Run:  python -m unittest discover -s tests -v   (from the yalla folder)"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lexer import tokenize
from parser import parse
from semantic import analyze
from grammar import GRAMMAR, START
from first_follow import compute_first, compute_follow, build_ll1_table
from symbol_table import TABLE_KINDS


def types(src):
    toks, errs = tokenize(src)
    return [t.type for t in toks], errs

def front(src):
    toks, lex = tokenize(src)
    tree, syn = parse(toks)
    return tree, lex + syn

def sem(src, kind="hash"):
    tree, errs = front(src)
    assert not errs, errs
    return analyze(tree, kind)[1]

def msgs(findings, kind):
    return [m for k, _, m in findings if k == kind]


class LexerTests(unittest.TestCase):
    def test_basic_tokens(self):
        t, e = types("let x = 2.5 + y")
        self.assertEqual(t, ["LET", "ID", "ASSIGN", "NUMBER", "PLUS", "ID", "EOF"]); self.assertEqual(e, [])

    def test_longest_match_and_equality(self):
        t, _ = types("a >= b ?= c != d > e")
        self.assertEqual(t.count("RELOP"), 4)

    def test_keyword_vs_identifier(self):
        t, _ = types("when whenever")
        self.assertEqual(t[:2], ["WHEN", "ID"])

    def test_comments_and_line_numbers(self):
        toks, _ = tokenize("SMS one\nSMS{\nx\ny\n}SMS\nlet a = 1")
        self.assertEqual(toks[0].type, "LET"); self.assertEqual(toks[0].line, 6)

    def test_sms_prefix_is_identifier(self):
        t, _ = types("SMSx")
        self.assertEqual(t, ["ID", "EOF"])

    def test_lexical_errors(self):
        _, e = types("let a = 5 @ 3"); self.assertEqual(e[0][0:2], ("Lexical", 1))
        _, e = types('say "hi');       self.assertIn("closing quote", e[0][2])
        _, e = types("SMS{ never closed"); self.assertIn("never closed", e[0][2])
        _, e = types("a ? b");          self.assertEqual(e[0][0], "Lexical")


class GrammarTests(unittest.TestCase):
    def test_grammar_is_ll1(self):
        first = compute_first(GRAMMAR); follow = compute_follow(GRAMMAR, first, START)
        _, conflicts = build_ll1_table(GRAMMAR, first, follow)
        self.assertEqual(conflicts, [])

    def test_known_sets(self):
        first = compute_first(GRAMMAR); follow = compute_follow(GRAMMAR, first, START)
        self.assertEqual(first["factor"], {"NUMBER", "STRING", "ID", "LPAREN"})
        self.assertEqual(first["expr_t"], {"PLUS", "MINUS", "ε"})
        self.assertIn("$", follow["program"]); self.assertEqual(follow["cond"], {"RPAREN"})


class ParserTests(unittest.TestCase):
    def test_valid_program(self):
        tree, errs = front("let a = 1\nwhen (a ?= 1) { say a } otherwise { say 2 }\n"
                           "from i = 1 to 3 { say i }\nrepeat 2 times { say \"x\" }")
        self.assertEqual(errs, []); self.assertEqual([c.name for c in tree.children],
                                                     ["decl", "when", "from", "repeat"])

    def test_precedence_and_left_associativity(self):
        tree, _ = front("say 1 + 2 * 3 - 4")
        top = tree.children[0].children[0]
        self.assertEqual(top.children[1].name, "MINUS")            # (1 + 2*3) - 4
        self.assertEqual(top.children[0].children[2].name, "term") # the 2*3 sits under '+'

    def test_syntax_errors(self):
        for src, part in [("let = 5", "variable name"), ("say 1 +", "expected a value"),
                          ("when (x > 1 { say 1 }", "expected ')'"), ("say 1 }", "unexpected '}'"),
                          ("when (1 > 0) { say 1", "expected '}'"), ("let a = 5 let b", "expected '='")]:
            _, errs = front(src)
            self.assertTrue(any(part in m for _, _, m in errs), (src, errs))

    def test_recovery_reports_two_errors(self):
        _, errs = front("let = 1\nsay 2\nlet = 3")
        self.assertEqual(len(errs), 2)

    def test_empty_and_garbage_terminate(self):
        for src in ["", "}}}}", ") ) )", "let let let", "{ { {"]:
            front(src)                                              # must not hang or crash


class SemanticTests(unittest.TestCase):
    def test_clean_program(self):
        self.assertEqual(sem("let a = 1\nsay a"), [])

    def test_undeclared_redeclared_fixed(self):
        f = sem("say ghost\nlet a = 1\nlet a = 2\nfixed p = 3\np = 4\nsay a\nsay p")
        text = " | ".join(m for _, _, m in f)
        for part in ["'ghost' is not declared", "already declared", "'p' is fixed"]:
            self.assertIn(part, text)

    def test_scopes_hide_and_expire(self):
        self.assertEqual(sem("let x = 1\nwhen (x ?= 1) { let x = 2\n say x }\nsay x"), [])
        f = sem("when (1 ?= 1) { let inner = 1\n say inner }\nsay inner")
        self.assertIn("'inner' is not declared", msgs(f, "Semantic"))

    def test_types(self):
        f = sem('let n = 1\nlet s = "a"\nsay n + s\nn = s\nwhen (n > s) { say n }')
        self.assertEqual(len(msgs(f, "Semantic")), 3)

    def test_runtime_division_by_zero(self):
        self.assertIn("division by zero", msgs(sem("say 10 / 0"), "Runtime"))
        self.assertIn("division by zero", msgs(sem("say 10 / (5 - 5)"), "Runtime"))   # constant folding

    def test_loop_variable_rules(self):
        f = sem("from i = 1 to 3 { i = 2\n say i }")
        self.assertTrue(any("loop variable" in m for m in msgs(f, "Semantic")))

    def test_unused_warning(self):
        self.assertIn("'a' is declared but never read", msgs(sem("let a = 1"), "Warning"))

    def test_same_results_for_all_table_types(self):
        src = "let a = 1\nlet b = a + 1\nsay ghost\nlet a = 3\nsay b"
        base = sem(src, "hash")
        for k in TABLE_KINDS:
            self.assertEqual(sem(src, k), base, k)


if __name__ == "__main__":
    unittest.main()
