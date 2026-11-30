"""
Unit tests for the GPX Lexer.
"""

import unittest
from compiler.lexer import Lexer, LexerError
from compiler.tokens import TokenType


class TestLexer(unittest.TestCase):
    def test_keywords_and_identifiers(self):
        src = "let fn return if else while true false my_var_123"
        lexer = Lexer(src)
        tokens = lexer.tokenize()
        expected = [
            TokenType.LET, TokenType.FN, TokenType.RETURN,
            TokenType.IF, TokenType.ELSE, TokenType.WHILE,
            TokenType.TRUE, TokenType.FALSE, TokenType.IDENTIFIER,
            TokenType.EOF
        ]
        self.assertEqual([t.type for t in tokens], expected)
        self.assertEqual(tokens[-2].value, "my_var_123")

    def test_operators_and_punctuation(self):
        src = "+ - * / % = == != < <= > >= && || ! -> ; : , ( ) { } [ ]"
        lexer = Lexer(src)
        tokens = lexer.tokenize()
        expected = [
            TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH, TokenType.PERCENT,
            TokenType.ASSIGN, TokenType.EQ, TokenType.NOT_EQ,
            TokenType.LT, TokenType.LTE, TokenType.GT, TokenType.GTE,
            TokenType.AND_AND, TokenType.OR_OR, TokenType.BANG,
            TokenType.ARROW, TokenType.SEMICOLON, TokenType.COLON, TokenType.COMMA,
            TokenType.LPAREN, TokenType.RPAREN,
            TokenType.LBRACE, TokenType.RBRACE,
            TokenType.LBRACKET, TokenType.RBRACKET,
            TokenType.EOF
        ]
        self.assertEqual([t.type for t in tokens], expected)

    def test_literals(self):
        src = '42 "hello world" true false'
        tokens = Lexer(src).tokenize()
        self.assertEqual(tokens[0].value, 42)
        self.assertEqual(tokens[1].value, "hello world")
        self.assertEqual(tokens[2].value, True)
        self.assertEqual(tokens[3].value, False)

    def test_comments(self):
        src = """
        // Line comment
        let x = 10; /* Multi-line
                       comment */
        let y = 20;
        """
        tokens = Lexer(src).tokenize()
        id_tokens = [t.value for t in tokens if t.type == TokenType.IDENTIFIER]
        self.assertEqual(id_tokens, ["x", "y"])

    def test_unterminated_string_raises(self):
        with self.assertRaises(LexerError):
            Lexer('"unclosed string').tokenize()


if __name__ == "__main__":
    unittest.main()
