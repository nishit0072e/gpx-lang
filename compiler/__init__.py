"""
GPX Compiler package.
"""

__version__ = "0.8.0"

from compiler.tokens import Token, TokenType
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.symbols import Symbol, FunctionSymbol, Scope, Type
from compiler.ir import IRGenerator, IRModule, IRFunction
from compiler.ir_vm import IRVirtualMachine, VMError
from compiler.preprocessor import Preprocessor, PreprocessorError
from compiler import ast_nodes

__all__ = [
    "Token",
    "TokenType",
    "Lexer",
    "LexerError",
    "Parser",
    "ParserError",
    "SemanticAnalyzer",
    "SemanticError",
    "Symbol",
    "FunctionSymbol",
    "Scope",
    "Type",
    "IRGenerator",
    "IRModule",
    "IRFunction",
    "IRVirtualMachine",
    "VMError",
    "IROptimizer",
    "Preprocessor",
    "PreprocessorError",
    "ast_nodes",
]
