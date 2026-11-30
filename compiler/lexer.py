"""
Lexer (Tokenizer) for the GPX programming language.
"""

from typing import List
from compiler.tokens import Token, TokenType, KEYWORDS


class LexerError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(f"Lexer error at line {line}, col {column}: {message}")
        self.line = line
        self.column = column


CAN_END_STMT_TOKENS = {
    TokenType.IDENTIFIER,
    TokenType.INTEGER,
    TokenType.FLOAT,
    TokenType.STRING,
    TokenType.CHAR,
    TokenType.TRUE,
    TokenType.FALSE,
    TokenType.NULL,
    TokenType.RPAREN,
    TokenType.RBRACKET,
    TokenType.BREAK,
    TokenType.CONTINUE,
    TokenType.RETURN,
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []

    def current_char(self) -> str:
        if self.pos >= len(self.source):
            return ""
        return self.source[self.pos]

    def peek(self, offset: int = 1) -> str:
        target = self.pos + offset
        if target >= len(self.source):
            return ""
        return self.source[target]

    def advance(self) -> str:
        ch = self.current_char()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def skip_whitespace_and_comments(self) -> bool:
        """Skips whitespace and comments, returning True if at least one newline was encountered."""
        saw_newline = False
        while self.pos < len(self.source):
            ch = self.current_char()
            if ch == "\n":
                saw_newline = True
                self.advance()
            elif ch in " \t\r":
                self.advance()
            elif ch == "/" and self.peek() == "/":
                # Single-line comment
                while self.pos < len(self.source) and self.current_char() != "\n":
                    self.advance()
            elif ch == "/" and self.peek() == "*":
                # Multi-line comment
                start_line, start_col = self.line, self.column
                self.advance()  # /
                self.advance()  # *
                while self.pos < len(self.source):
                    if self.current_char() == "\n":
                        saw_newline = True
                    if self.current_char() == "*" and self.peek() == "/":
                        self.advance()  # *
                        self.advance()  # /
                        break
                    self.advance()
                else:
                    raise LexerError("Unclosed multi-line comment", start_line, start_col)
            else:
                break
        return saw_newline

    def _read_escape_sequence(self, start_line: int, start_col: int) -> str:
        r"""Parse full suite of C/GPX escape sequences: \n, \t, \r, \a, \b, \f, \v, \\, \', \", \0, \xHH, \ooo."""
        self.advance()  # Consume '\'
        if self.pos >= len(self.source):
            raise LexerError("Unfinished escape sequence at end of input", start_line, start_col)

        esc = self.current_char()
        escape_map = {
            "n": "\n",
            "t": "\t",
            "r": "\r",
            "a": "\a",
            "b": "\b",
            "f": "\f",
            "v": "\v",
            "\\": "\\",
            "'": "'",
            '"': '"',
            "0": "\0",
        }

        if esc in escape_map:
            self.advance()
            return escape_map[esc]

        # Hexadecimal escape: \xHH (e.g. \x1b, \x41)
        if esc in ("x", "X"):
            self.advance()  # Consume 'x'
            hex_digits = []
            for _ in range(2):
                if self.pos < len(self.source) and self.current_char() in "0123456789abcdefABCDEF":
                    hex_digits.append(self.advance())
                else:
                    break
            if not hex_digits:
                raise LexerError("\\x used with no following hex digits", start_line, start_col)
            code_point = int("".join(hex_digits), 16)
            return chr(code_point)

        # Octal escape: \ooo (1 to 3 octal digits)
        if esc in "01234567":
            oct_digits = []
            for _ in range(3):
                if self.pos < len(self.source) and self.current_char() in "01234567":
                    oct_digits.append(self.advance())
                else:
                    break
            code_point = int("".join(oct_digits), 8)
            return chr(code_point)

        # Unknown escape - treat literally
        self.advance()
        return esc

    def read_number(self) -> Token:
        start_line, start_col = self.line, self.column
        digits = []
        is_float = False

        # Hexadecimal integer literal (0x... or 0X...)
        if self.current_char() == "0" and self.peek() in ("x", "X"):
            self.advance()  # consume '0'
            self.advance()  # consume 'x'/'X'
            hex_chars = []
            while self.current_char() in "0123456789abcdefABCDEF_":
                c = self.advance()
                if c != "_":
                    hex_chars.append(c)
            if not hex_chars:
                raise LexerError("Invalid hexadecimal literal", start_line, start_col)
            if self.current_char() in ("l", "L"):
                self.advance()
            val = int("".join(hex_chars), 16)
            return Token(TokenType.INTEGER, val, start_line, start_col)

        # Binary integer literal (0b... or 0B...)
        if self.current_char() == "0" and self.peek() in ("b", "B"):
            self.advance()  # consume '0'
            self.advance()  # consume 'b'/'B'
            bin_chars = []
            while self.current_char() in "01_":
                c = self.advance()
                if c != "_":
                    bin_chars.append(c)
            if not bin_chars:
                raise LexerError("Invalid binary literal", start_line, start_col)
            if self.current_char() in ("l", "L"):
                self.advance()
            val = int("".join(bin_chars), 2)
            return Token(TokenType.INTEGER, val, start_line, start_col)

        if self.current_char() == ".":
            is_float = True
            digits.append("0")
            digits.append(self.advance())  # Consume '.'
            while self.current_char().isdigit():
                digits.append(self.advance())
        else:
            while self.current_char().isdigit():
                digits.append(self.advance())

            # Check for fractional part
            if self.current_char() == "." and self.peek().isdigit():
                is_float = True
                digits.append(self.advance())  # Consume '.'
                while self.current_char().isdigit():
                    digits.append(self.advance())

        # Exponent part (e.g. 1e-4, 2.5E+3)
        if self.current_char() in ("e", "E"):
            is_float = True
            digits.append(self.advance())
            if self.current_char() in ("+", "-"):
                digits.append(self.advance())
            while self.current_char().isdigit():
                digits.append(self.advance())

        has_suffix = False
        is_double = True
        if self.current_char() in ("f", "F", "d", "D"):
            next_ch = self.peek()
            if not (next_ch.isalnum() or next_ch == "_"):
                has_suffix = True
                is_double = self.current_char() in ("d", "D")
                self.advance()

        if is_float or has_suffix:
            val = float("".join(digits))
            return Token(TokenType.FLOAT, val, start_line, start_col, is_double=is_double)

        # Optional integer suffix 'L' or 'l' for long
        if self.current_char() in ("l", "L"):
            self.advance()

        val = int("".join(digits))
        return Token(TokenType.INTEGER, val, start_line, start_col)

    def read_identifier_or_keyword(self) -> Token:
        start_line, start_col = self.line, self.column
        chars = []
        while self.current_char().isalnum() or self.current_char() == "_":
            chars.append(self.advance())
        text = "".join(chars)
        tok_type = KEYWORDS.get(text, TokenType.IDENTIFIER)
        val = text
        if tok_type == TokenType.TRUE:
            val = True
        elif tok_type == TokenType.FALSE:
            val = False
        return Token(tok_type, val, start_line, start_col)

    def read_char(self) -> Token:
        start_line, start_col = self.line, self.column
        self.advance()  # Consume opening quote '
        if self.current_char() == "'":
            raise LexerError("Empty character literal", start_line, start_col)

        if self.current_char() == "\\":
            ch = self._read_escape_sequence(start_line, start_col)
        else:
            ch = self.advance()

        if self.current_char() != "'":
            raise LexerError("Unclosed character literal", start_line, start_col)
        self.advance()  # Consume closing quote '
        return Token(TokenType.CHAR, ch, start_line, start_col)

    def read_string(self) -> Token:
        start_line, start_col = self.line, self.column
        self.advance()  # Consume opening quote "
        chars = []

        while self.pos < len(self.source) and self.current_char() != '"':
            if self.current_char() == "\n":
                raise LexerError("Unterminated string literal", start_line, start_col)
            if self.current_char() == "\\":
                chars.append(self._read_escape_sequence(start_line, start_col))
            else:
                chars.append(self.advance())

        if self.current_char() != '"':
            raise LexerError("Unterminated string literal", start_line, start_col)
        self.advance()  # Consume closing quote
        return Token(TokenType.STRING, "".join(chars), start_line, start_col)

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []

        while self.pos < len(self.source):
            line_before, col_before = self.line, self.column
            saw_newline = self.skip_whitespace_and_comments()

            # Automatic Semicolon Insertion (ASI):
            # If a newline was crossed and the previous token can terminate a statement,
            # synthesize a SEMICOLON token (unless one is already there).
            if saw_newline and tokens:
                last_tok = tokens[-1]
                if last_tok.type in CAN_END_STMT_TOKENS:
                    tokens.append(Token(TokenType.SEMICOLON, ";", line_before, col_before))

            if self.pos >= len(self.source):
                break

            ch = self.current_char()
            line, col = self.line, self.column

            # Numbers (including .5 leading decimals)
            if ch.isdigit() or (ch == "." and self.peek().isdigit()):
                tokens.append(self.read_number())
            # Identifiers and keywords
            elif ch.isalpha() or ch == "_":
                tokens.append(self.read_identifier_or_keyword())
            # String literals
            elif ch == '"':
                tokens.append(self.read_string())
            # Character literals
            elif ch == "'":
                tokens.append(self.read_char())
            # Two-character or one-character operators & delimiters
            elif ch == "." and self.peek() == ".":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.DOT_DOT, "..", line, col))
            elif ch == ".":
                self.advance()
                tokens.append(Token(TokenType.DOT, ".", line, col))
            elif ch == "-" and self.peek() == ">":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.ARROW, "->", line, col))
            elif ch == "=" and self.peek() == "=":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.EQ, "==", line, col))
            elif ch == "!" and self.peek() == "=":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.NOT_EQ, "!=", line, col))
            elif ch == "<" and self.peek() == "<":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.SHL, "<<", line, col))
            elif ch == ">" and self.peek() == ">":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.SHR, ">>", line, col))
            elif ch == "<" and self.peek() == "=":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.LTE, "<=", line, col))
            elif ch == ">" and self.peek() == "=":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.GTE, ">=", line, col))
            elif ch == ":" and self.peek() == ":":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.COLON_COLON, "::", line, col))
            elif ch == "&" and self.peek() == "&":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.AND_AND, "&&", line, col))
            elif ch == "&":
                self.advance()
                tokens.append(Token(TokenType.AMP, "&", line, col))
            elif ch == "|" and self.peek() == "|":
                self.advance()
                self.advance()
                tokens.append(Token(TokenType.OR_OR, "||", line, col))
            elif ch == "|":
                self.advance()
                tokens.append(Token(TokenType.PIPE, "|", line, col))
            elif ch == "^":
                self.advance()
                tokens.append(Token(TokenType.CARET, "^", line, col))
            elif ch == "~":
                self.advance()
                tokens.append(Token(TokenType.TILDE, "~", line, col))
            # Single-character tokens
            elif ch == "+":
                self.advance()
                tokens.append(Token(TokenType.PLUS, "+", line, col))
            elif ch == "-":
                self.advance()
                tokens.append(Token(TokenType.MINUS, "-", line, col))
            elif ch == "*":
                self.advance()
                tokens.append(Token(TokenType.STAR, "*", line, col))
            elif ch == "/":
                self.advance()
                tokens.append(Token(TokenType.SLASH, "/", line, col))
            elif ch == "%":
                self.advance()
                tokens.append(Token(TokenType.PERCENT, "%", line, col))
            elif ch == "=":
                self.advance()
                tokens.append(Token(TokenType.ASSIGN, "=", line, col))
            elif ch == "<":
                self.advance()
                tokens.append(Token(TokenType.LT, "<", line, col))
            elif ch == ">":
                self.advance()
                tokens.append(Token(TokenType.GT, ">", line, col))
            elif ch == "!":
                self.advance()
                tokens.append(Token(TokenType.BANG, "!", line, col))
            elif ch == "(":
                self.advance()
                tokens.append(Token(TokenType.LPAREN, "(", line, col))
            elif ch == ")":
                self.advance()
                tokens.append(Token(TokenType.RPAREN, ")", line, col))
            elif ch == "{":
                self.advance()
                tokens.append(Token(TokenType.LBRACE, "{", line, col))
            elif ch == "}":
                self.advance()
                tokens.append(Token(TokenType.RBRACE, "}", line, col))
            elif ch == "[":
                self.advance()
                tokens.append(Token(TokenType.LBRACKET, "[", line, col))
            elif ch == "]":
                self.advance()
                tokens.append(Token(TokenType.RBRACKET, "]", line, col))
            elif ch == ":":
                self.advance()
                tokens.append(Token(TokenType.COLON, ":", line, col))
            elif ch == ";":
                self.advance()
                tokens.append(Token(TokenType.SEMICOLON, ";", line, col))
            elif ch == ",":
                self.advance()
                tokens.append(Token(TokenType.COMMA, ",", line, col))
            else:
                raise LexerError(f"Unexpected character: {ch!r}", line, col)

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens
