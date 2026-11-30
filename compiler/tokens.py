"""
Token definitions for the GPX programming language.
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any


class TokenType(Enum):
    # Keywords
    LET = auto()
    FN = auto()
    RETURN = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    DO = auto()
    FOR = auto()
    IN = auto()
    STRUCT = auto()
    UNION = auto()
    TRUE = auto()
    FALSE = auto()

    # Literals
    IDENTIFIER = auto()
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    CHAR = auto()

    # Operators
    PLUS = auto()         # +
    MINUS = auto()        # -
    STAR = auto()         # *
    SLASH = auto()        # /
    PERCENT = auto()      # %
    ASSIGN = auto()       # =

    # Relational & Logical
    EQ = auto()           # ==
    NOT_EQ = auto()       # !=
    LT = auto()           # <
    LTE = auto()          # <=
    GT = auto()           # >
    GTE = auto()          # >=
    AND_AND = auto()      # &&
    OR_OR = auto()        # ||
    BANG = auto()         # !

    # Delimiters & Punctuation
    LPAREN = auto()       # (
    RPAREN = auto()       # )
    LBRACE = auto()       # {
    RBRACE = auto()       # }
    LBRACKET = auto()     # [
    RBRACKET = auto()     # ]
    COMMA = auto()        # ,
    COLON = auto()        # :
    SEMICOLON = auto()    # ;
    ARROW = auto()        # ->
    DOT = auto()          # .
    DOT_DOT = auto()      # ..
    AMP = auto()          # &
    PIPE = auto()         # |
    CARET = auto()        # ^
    TILDE = auto()        # ~
    SHL = auto()          # <<
    SHR = auto()          # >>
    COLON_COLON = auto()  # ::
    NULL = auto()         # null
    SIZEOF = auto()       # sizeof
    BREAK = auto()        # break
    CONTINUE = auto()     # continue
    AS = auto()           # as
    CONST = auto()        # const
    ENUM = auto()         # enum
    SWITCH = auto()       # switch
    CASE = auto()         # case
    DEFAULT = auto()      # default
    REPEAT = auto()       # repeat
    IMPORT = auto()       # import
    FROM = auto()         # from
    PUB = auto()          # pub / public
    PRIV = auto()         # priv / private
    INTERFACE = auto()    # interface / trait
    IMPLEMENTS = auto()   # implements
    OPERATOR = auto()     # operator

    # Special
    EOF = auto()


KEYWORDS: dict[str, TokenType] = {
    "let": TokenType.LET,
    "fn": TokenType.FN,
    "return": TokenType.RETURN,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "do": TokenType.DO,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "struct": TokenType.STRUCT,
    "union": TokenType.UNION,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "null": TokenType.NULL,
    "sizeof": TokenType.SIZEOF,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "as": TokenType.AS,
    "const": TokenType.CONST,
    "enum": TokenType.ENUM,
    "switch": TokenType.SWITCH,
    "case": TokenType.CASE,
    "default": TokenType.DEFAULT,
    "import": TokenType.IMPORT,
    "from": TokenType.FROM,
    "pub": TokenType.PUB,
    "public": TokenType.PUB,
    "priv": TokenType.PRIV,
    "private": TokenType.PRIV,
    "interface": TokenType.INTERFACE,
    "trait": TokenType.INTERFACE,
    "implements": TokenType.IMPLEMENTS,
    "operator": TokenType.OPERATOR,
    # Friendly synonyms & constructs
    "and": TokenType.AND_AND,
    "or": TokenType.OR_OR,
    "not": TokenType.BANG,
    "repeat": TokenType.REPEAT,
    "when": TokenType.SWITCH,
}


@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    column: int
    is_double: bool = True

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, L{self.line}:C{self.column})"
