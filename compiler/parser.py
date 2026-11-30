"""
Recursive Descent Parser for the GPX programming language.
"""

from typing import List, Optional
from compiler.tokens import Token, TokenType
from compiler.ast_nodes import (
    Program, Stmt, Expr, VarDecl, FunctionDecl, Param,
    Block, IfStmt, WhileStmt, DoWhileStmt, ForStmt, ForEachStmt, RepeatStmt,
    ReturnStmt, AssignStmt, MemberAssignStmt, ExprStmt,
    BinaryOp, UnaryOp, IntegerLiteral, FloatLiteral, CharLiteral,
    BooleanLiteral, StringLiteral, IdentifierExpr, CallExpr,
    StructDecl, UnionDecl, StructField, MemberAccessExpr, StructInitExpr,
    InterfaceDecl, InterfaceMethod,
    NullLiteral, AddressOfExpr, DerefExpr, IndirectMemberAccessExpr,
    DerefAssignStmt, IndirectMemberAssignStmt,
    IndexExpr, ArrayLiteralExpr, ArrayRepeatInitExpr, IndexAssignStmt,
    SizeofExpr, CastExpr, BreakStmt, ContinueStmt,
    ConstDecl, EnumVariant, EnumDecl, CaseClause, SwitchStmt, ScopeAccessExpr,
    MethodCallExpr, ImportDecl, ImportSymbol
)


class ParserError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"Parser error at line {token.line}, col {token.column}: {message} (found {token.type.name} {token.value!r})")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.known_types: set[str] = {
            "bool", "byte", "short", "int", "long", "char",
            "float", "double", "string", "void"
        }

    def current_token(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]  # EOF token

    def peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self) -> Token:
        tok = self.current_token()
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def match(self, *expected_types: TokenType) -> bool:
        if self.current_token().type in expected_types:
            self.advance()
            return True
        return False

    def expect(self, expected_type: TokenType, error_msg: Optional[str] = None) -> Token:
        tok = self.current_token()
        if tok.type == expected_type:
            return self.advance()
        msg = error_msg or f"Expected token {expected_type.name}"
        raise ParserError(msg, tok)

    def expect_semicolon(self, error_msg: Optional[str] = None) -> None:
        """Consumes a SEMICOLON or accepts EOF or RBRACE at the end of input/block without error."""
        if self.current_token().type in (TokenType.SEMICOLON, TokenType.EOF, TokenType.RBRACE):
            if self.current_token().type == TokenType.SEMICOLON:
                self.advance()
            return
        raise ParserError(error_msg or "Expected ';'", self.current_token())

    def _is_generic_instantiation(self) -> bool:
        """Determines via lookahead whether a '<' token begins a generic type list."""
        if self.current_token().type != TokenType.LT:
            return False
        depth = 0
        p = self.pos
        while p < len(self.tokens):
            t = self.tokens[p]
            if t.type == TokenType.LT:
                depth += 1
            elif t.type == TokenType.GT:
                depth -= 1
                if depth == 0:
                    next_p = p + 1
                    if next_p < len(self.tokens):
                        next_tok = self.tokens[next_p]
                        if next_tok.type in (TokenType.LPAREN, TokenType.LBRACE):
                            return True
                    return False
            elif t.type in (TokenType.SEMICOLON, TokenType.RBRACE, TokenType.ASSIGN, TokenType.EOF):
                return False
            p += 1
        return False

    def _parse_generic_type_args(self) -> List[str]:
        """Parses '<Type1, Type2, ...>' returning a list of type strings."""
        self.expect(TokenType.LT, "Expected '<'")
        type_args: List[str] = []
        while self.current_token().type not in (TokenType.GT, TokenType.EOF):
            type_args.append(self.parse_type())
            if not self.match(TokenType.COMMA):
                break
        self.expect(TokenType.GT, "Expected '>' after generic type arguments")
        return type_args

    # -----------------------------------------------------
    # Parsing Entry Point
    # -----------------------------------------------------

    def parse(self) -> Program:
        declarations: List[Stmt] = []
        while self.current_token().type != TokenType.EOF:
            declarations.append(self.parse_top_level_item())
        return Program(declarations=declarations)

    def parse_top_level_item(self) -> Stmt:
        tok_type = self.current_token().type
        if tok_type in (TokenType.PUB, TokenType.PRIV):
            vis = "pub" if tok_type == TokenType.PUB else "priv"
            self.advance()
            next_tok = self.current_token().type
            if next_tok == TokenType.FN:
                fn_decl = self.parse_function_decl()
                fn_decl.visibility = vis
                return fn_decl
            elif next_tok == TokenType.STRUCT:
                return self.parse_struct_decl()
            elif next_tok == TokenType.INTERFACE:
                return self.parse_interface_decl()
            elif next_tok == TokenType.UNION:
                return self.parse_union_decl()
        elif tok_type == TokenType.FN:
            return self.parse_function_decl()
        elif tok_type == TokenType.STRUCT:
            return self.parse_struct_decl()
        elif tok_type == TokenType.INTERFACE:
            return self.parse_interface_decl()
        elif tok_type == TokenType.UNION:
            return self.parse_union_decl()
        elif tok_type == TokenType.LET:
            return self.parse_var_decl()
        elif tok_type == TokenType.CONST:
            return self.parse_const_decl()
        elif tok_type == TokenType.ENUM:
            return self.parse_enum_decl()
        elif tok_type in (TokenType.IMPORT, TokenType.FROM):
            return self.parse_import_decl()
        else:
            # Allow top-level statements/expressions for scripting ease
            return self.parse_statement()

    # -----------------------------------------------------
    # Declarations
    # -----------------------------------------------------

    def parse_type(self) -> str:
        pointers = ""
        while self.match(TokenType.STAR):
            pointers += "*"
        if self.match(TokenType.LBRACKET):
            elem_type = self.parse_type()
            self.expect(TokenType.SEMICOLON, "Expected ';' in array type [T; N]")
            size_tok = self.expect(TokenType.INTEGER, "Expected integer array size in [T; N]")
            self.expect(TokenType.RBRACKET, "Expected ']' after array type")
            return f"{pointers}[{elem_type}; {size_tok.value}]"
        base_tok = self.expect(TokenType.IDENTIFIER, "Expected type name")
        base_type = base_tok.value
        while self.match(TokenType.DOT) or self.match(TokenType.COLON_COLON):
            sub_tok = self.expect(TokenType.IDENTIFIER, "Expected member type name")
            base_type = f"{base_type}.{sub_tok.value}"
        if self.match(TokenType.LT):
            type_args: List[str] = []
            while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                type_args.append(self.parse_type())
                if not self.match(TokenType.COMMA):
                    break
            self.expect(TokenType.GT, "Expected '>' after generic type arguments")
            base_type = f"{base_type}<{', '.join(type_args)}>"
        return f"{pointers}{base_type}"

    def parse_struct_decl(self) -> StructDecl:
        self.expect(TokenType.STRUCT)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected struct name")
        self.known_types.add(name_tok.value)
        type_params: List[str] = []
        if self.match(TokenType.LT):
            while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                tp_tok = self.expect(TokenType.IDENTIFIER, "Expected type parameter name")
                type_params.append(tp_tok.value)
                if not self.match(TokenType.COMMA):
                    break
            self.expect(TokenType.GT, "Expected '>' after generic type parameters")

        implements: List[str] = []
        if self.match(TokenType.IMPLEMENTS):
            while True:
                if_tok = self.expect(TokenType.IDENTIFIER, "Expected interface name after 'implements'")
                implements.append(if_tok.value)
                if not self.match(TokenType.COMMA):
                    break

        self.expect(TokenType.LBRACE, "Expected '{' after struct name")
        fields: List[StructField] = []
        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            vis = "pub"
            if self.match(TokenType.PUB):
                vis = "pub"
            elif self.match(TokenType.PRIV):
                vis = "priv"
            f_name = self.expect(TokenType.IDENTIFIER, "Expected field name").value
            self.expect(TokenType.COLON, "Expected ':' after field name")
            f_type = self.parse_type()
            fields.append(StructField(name=f_name, type_name=f_type, visibility=vis))
            if not self.match(TokenType.SEMICOLON):
                self.match(TokenType.COMMA)
        self.expect(TokenType.RBRACE, "Expected '}' after struct body")
        self.match(TokenType.SEMICOLON)  # Optional semicolon after struct decl
        return StructDecl(name=name_tok.value, fields=fields, type_params=type_params or None, implements=implements or None)

    def parse_interface_decl(self) -> InterfaceDecl:
        self.expect(TokenType.INTERFACE)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected interface name")
        self.known_types.add(name_tok.value)
        type_params: List[str] = []
        if self.match(TokenType.LT):
            while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                tp_tok = self.expect(TokenType.IDENTIFIER, "Expected type parameter name")
                type_params.append(tp_tok.value)
                if not self.match(TokenType.COMMA):
                    break
            self.expect(TokenType.GT, "Expected '>' after generic type parameters")
        self.expect(TokenType.LBRACE, "Expected '{' after interface name")
        methods: List[InterfaceMethod] = []
        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            if self.match(TokenType.PUB):
                pass
            self.expect(TokenType.FN, "Expected 'fn' in interface method declaration")
            m_name = self.expect(TokenType.IDENTIFIER, "Expected method name").value
            self.expect(TokenType.LPAREN, "Expected '(' after method name")
            params: List[Param] = []
            if self.current_token().type != TokenType.RPAREN:
                while True:
                    p_name = self.expect(TokenType.IDENTIFIER, "Expected parameter name").value
                    self.expect(TokenType.COLON, "Expected ':' after parameter name")
                    p_type = self.parse_type()
                    params.append(Param(name=p_name, type_name=p_type))
                    if not self.match(TokenType.COMMA):
                        break
            self.expect(TokenType.RPAREN, "Expected ')' after parameter list")
            ret_type = "void"
            if self.match(TokenType.ARROW) or self.match(TokenType.COLON):
                ret_type = self.parse_type()
            self.match(TokenType.SEMICOLON)
            methods.append(InterfaceMethod(name=m_name, params=params, return_type=ret_type))
        self.expect(TokenType.RBRACE, "Expected '}' after interface body")
        self.match(TokenType.SEMICOLON)
        return InterfaceDecl(name=name_tok.value, methods=methods, type_params=type_params or None)

    def parse_union_decl(self) -> UnionDecl:
        self.expect(TokenType.UNION)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected union name")
        self.known_types.add(name_tok.value)
        self.expect(TokenType.LBRACE, "Expected '{' after union name")
        fields: List[StructField] = []
        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            f_name = self.expect(TokenType.IDENTIFIER, "Expected field name").value
            self.expect(TokenType.COLON, "Expected ':' after field name")
            f_type = self.parse_type()
            fields.append(StructField(name=f_name, type_name=f_type))
            if not self.match(TokenType.SEMICOLON):
                self.match(TokenType.COMMA)
        self.expect(TokenType.RBRACE, "Expected '}' after union body")
        self.match(TokenType.SEMICOLON)  # Optional semicolon after union decl
        return UnionDecl(name=name_tok.value, fields=fields)

    def parse_function_decl(self) -> FunctionDecl:
        self.expect(TokenType.FN)
        receiver: Optional[Param] = None
        is_operator = False
        op_symbol = None
        OP_TOKEN_MAP = {
            TokenType.PLUS: ("+", "add"),
            TokenType.MINUS: ("-", "sub"),
            TokenType.STAR: ("*", "mul"),
            TokenType.SLASH: ("/", "div"),
            TokenType.PERCENT: ("%", "mod"),
            TokenType.EQ: ("==", "eq"),
            TokenType.NOT_EQ: ("!=", "ne"),
            TokenType.LT: ("<", "lt"),
            TokenType.LTE: ("<=", "le"),
            TokenType.GT: (">", "gt"),
            TokenType.GTE: (">=", "ge"),
            TokenType.LBRACKET: ("[]", "index"),
        }
        if self.match(TokenType.LPAREN):
            # Struct receiver method: fn (self: *Type) method_name(...) or fn (self: Point) + (other: Point)
            rec_name_tok = self.expect(TokenType.IDENTIFIER, "Expected receiver name")
            self.expect(TokenType.COLON, "Expected ':' after receiver name")
            rec_type = self.parse_type()
            self.expect(TokenType.RPAREN, "Expected ')' after receiver declaration")
            receiver = Param(name=rec_name_tok.value, type_name=rec_type)
            base_type = rec_type.lstrip("*")
            clean_base = base_type.split("<")[0]

            cur_tok = self.current_token()
            if cur_tok.type in OP_TOKEN_MAP:
                self.advance()
                if cur_tok.type == TokenType.LBRACKET:
                    self.expect(TokenType.RBRACKET, "Expected ']' after '[' in operator[]")
                op_symbol, op_name = OP_TOKEN_MAP[cur_tok.type]
                is_operator = True
                func_name = f"{clean_base}_operator_{op_name}"
            elif self.match(TokenType.OPERATOR):
                op_tok = self.current_token()
                if op_tok.type in OP_TOKEN_MAP:
                    self.advance()
                    if op_tok.type == TokenType.LBRACKET:
                        self.expect(TokenType.RBRACKET, "Expected ']' after '[' in operator[]")
                    op_symbol, op_name = OP_TOKEN_MAP[op_tok.type]
                    is_operator = True
                    func_name = f"{clean_base}_operator_{op_name}"
                else:
                    name_tok = self.expect(TokenType.IDENTIFIER, "Expected operator name")
                    is_operator = True
                    func_name = f"{clean_base}_operator_{name_tok.value}"
            else:
                name_tok = self.expect(TokenType.IDENTIFIER, "Expected method name")
                func_name = f"{clean_base}_{name_tok.value}"
        else:
            name_tok = self.expect(TokenType.IDENTIFIER, "Expected function name")
            func_name = name_tok.value
            if self.match(TokenType.COLON_COLON) or self.match(TokenType.DOT):
                if self.match(TokenType.OPERATOR):
                    op_tok = self.current_token()
                    if op_tok.type in OP_TOKEN_MAP:
                        self.advance()
                        if op_tok.type == TokenType.LBRACKET:
                            self.expect(TokenType.RBRACKET, "Expected ']' after '[' in operator[]")
                        op_symbol, op_name = OP_TOKEN_MAP[op_tok.type]
                        is_operator = True
                        func_name = f"{name_tok.value}_operator_{op_name}"
                    else:
                        sub_tok = self.expect(TokenType.IDENTIFIER, "Expected operator name")
                        is_operator = True
                        func_name = f"{name_tok.value}_operator_{sub_tok.value}"
                else:
                    sub_tok = self.expect(TokenType.IDENTIFIER, "Expected function name after '::' or '.'")
                    func_name = f"{name_tok.value}_{sub_tok.value}"

        type_params: List[str] = []
        if receiver is not None and "<" in receiver.type_name:
            inner = receiver.type_name[receiver.type_name.index("<") + 1 : receiver.type_name.rindex(">")]
            for p in inner.split(","):
                p_clean = p.strip().lstrip("*")
                if p_clean and p_clean not in type_params:
                    type_params.append(p_clean)

        if self.match(TokenType.LT):
            while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                tp_tok = self.expect(TokenType.IDENTIFIER, "Expected type parameter name")
                if tp_tok.value not in type_params:
                    type_params.append(tp_tok.value)
                if not self.match(TokenType.COMMA):
                    break
            self.expect(TokenType.GT, "Expected '>' after generic type parameters")

        self.expect(TokenType.LPAREN, "Expected '(' after function name")

        params: List[Param] = []
        if receiver is not None:
            params.append(receiver)

        if self.current_token().type != TokenType.RPAREN:
            while True:
                p_name_tok = self.expect(TokenType.IDENTIFIER, "Expected parameter name")
                self.expect(TokenType.COLON, "Expected ':' after parameter name")
                p_type = self.parse_type()
                params.append(Param(name=p_name_tok.value, type_name=p_type))
                if not self.match(TokenType.COMMA):
                    break
        self.expect(TokenType.RPAREN, "Expected ')' after parameter list")

        return_type = "void"
        if self.match(TokenType.ARROW) or self.match(TokenType.COLON):
            return_type = self.parse_type()

        if self.match(TokenType.SEMICOLON):
            return FunctionDecl(name=func_name, params=params, return_type=return_type, body=None, receiver=receiver, type_params=type_params or None, is_operator=is_operator, operator_symbol=op_symbol)

        body = self.parse_block()
        return FunctionDecl(name=func_name, params=params, return_type=return_type, body=body, receiver=receiver, type_params=type_params or None, is_operator=is_operator, operator_symbol=op_symbol)

    def parse_var_decl(self) -> VarDecl:
        self.expect(TokenType.LET)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected variable name after 'let'")
        
        type_annotation: Optional[str] = None
        if self.match(TokenType.COLON):
            type_annotation = self.parse_type()

        initializer: Optional[Expr] = None
        if self.match(TokenType.ASSIGN):
            initializer = self.parse_expression()

        self.expect_semicolon("Expected ';' after variable declaration")
        return VarDecl(name=name_tok.value, type_annotation=type_annotation, initializer=initializer)

    def parse_const_decl(self) -> ConstDecl:
        self.expect(TokenType.CONST)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected constant name after 'const'")
        type_name: Optional[str] = None
        if self.match(TokenType.COLON):
            type_name = self.parse_type()
        self.expect(TokenType.ASSIGN, "Expected '=' in const declaration")
        initializer = self.parse_expression()
        self.expect_semicolon("Expected ';' after const declaration")
        return ConstDecl(name=name_tok.value, type_name=type_name, initializer=initializer)

    def parse_enum_decl(self) -> EnumDecl:
        self.expect(TokenType.ENUM)
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected enum name after 'enum'")
        self.known_types.add(name_tok.value)
        self.expect(TokenType.LBRACE, "Expected '{' after enum name")
        variants: List[EnumVariant] = []
        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            v_tok = self.expect(TokenType.IDENTIFIER, "Expected enum variant name")
            v_val: Optional[Expr] = None
            if self.match(TokenType.ASSIGN):
                v_val = self.parse_expression()
            variants.append(EnumVariant(name=v_tok.value, value=v_val))
            if not self.match(TokenType.COMMA):
                self.match(TokenType.SEMICOLON)
            else:
                self.match(TokenType.SEMICOLON)
        self.expect(TokenType.RBRACE, "Expected '}' after enum variants")
        self.match(TokenType.SEMICOLON)
        return EnumDecl(name=name_tok.value, variants=variants)

    def parse_import_decl(self) -> ImportDecl:
        if self.match(TokenType.FROM):
            # from "path" import ... or from path import ...
            is_system = False
            if self.match(TokenType.LT):
                is_system = True
                parts = []
                while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                    parts.append(str(self.advance().value))
                self.expect(TokenType.GT, "Expected '>' after system path in from-import")
                path = "".join(parts)
            elif self.current_token().type == TokenType.STRING:
                path = self.advance().value
            elif self.current_token().type == TokenType.IDENTIFIER:
                path = self.advance().value
            else:
                raise ParserError("Expected module path after 'from'", self.current_token())

            self.expect(TokenType.IMPORT, "Expected 'import' after module path in from-statement")
            symbols: List[ImportSymbol] = []
            has_brace = self.match(TokenType.LBRACE)
            while True:
                name_tok = self.expect(TokenType.IDENTIFIER, "Expected imported symbol name")
                alias = None
                if self.match(TokenType.AS):
                    alias = self.expect(TokenType.IDENTIFIER, "Expected alias after 'as'").value
                symbols.append(ImportSymbol(name=name_tok.value, alias=alias))
                if not self.match(TokenType.COMMA):
                    break
            if has_brace:
                self.expect(TokenType.RBRACE, "Expected '}' after import list")
            self.expect_semicolon("Expected ';' after import declaration")
            return ImportDecl(path=path, alias=None, symbols=symbols, is_system=is_system)

        self.expect(TokenType.IMPORT)
        is_system = False
        alias = None
        symbols = None

        if self.match(TokenType.LBRACE):
            # Selective import: import { a, b as c } from "path";
            symbols = []
            while self.current_token().type != TokenType.RBRACE:
                name_tok = self.expect(TokenType.IDENTIFIER, "Expected imported symbol name")
                sym_alias = None
                if self.match(TokenType.AS):
                    sym_alias = self.expect(TokenType.IDENTIFIER, "Expected alias after 'as'").value
                symbols.append(ImportSymbol(name=name_tok.value, alias=sym_alias))
                if not self.match(TokenType.COMMA):
                    break
            self.expect(TokenType.RBRACE, "Expected '}' after imported symbol list")
            self.expect(TokenType.FROM, "Expected 'from' after imported symbol list")

            if self.match(TokenType.LT):
                is_system = True
                parts = []
                while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                    parts.append(str(self.advance().value))
                self.expect(TokenType.GT, "Expected '>' after system path")
                path = "".join(parts)
            elif self.current_token().type == TokenType.STRING:
                path = self.advance().value
            elif self.current_token().type == TokenType.IDENTIFIER:
                path = self.advance().value
            else:
                raise ParserError("Expected module path string after 'from'", self.current_token())
        else:
            # Whole module import: import "path" [as alias]; or import <path> [as alias];
            if self.match(TokenType.LT):
                is_system = True
                parts = []
                while self.current_token().type not in (TokenType.GT, TokenType.EOF):
                    parts.append(str(self.advance().value))
                self.expect(TokenType.GT, "Expected '>' after system path")
                path = "".join(parts)
            elif self.current_token().type == TokenType.STRING:
                path = self.advance().value
            elif self.current_token().type == TokenType.IDENTIFIER:
                path = self.advance().value
            else:
                raise ParserError("Expected module path string, identifier, or '{' after 'import'", self.current_token())

            if self.match(TokenType.AS):
                alias_tok = self.expect(TokenType.IDENTIFIER, "Expected alias identifier after 'as'")
                alias = alias_tok.value

        self.expect_semicolon("Expected ';' after import declaration")
        return ImportDecl(path=path, alias=alias, symbols=symbols, is_system=is_system)

    # -----------------------------------------------------
    # Statements
    # -----------------------------------------------------

    def parse_statement(self) -> Stmt:
        tok_type = self.current_token().type
        if tok_type == TokenType.STRUCT:
            return self.parse_struct_decl()
        elif tok_type == TokenType.UNION:
            return self.parse_union_decl()
        elif tok_type == TokenType.LET:
            return self.parse_var_decl()
        elif tok_type == TokenType.CONST:
            return self.parse_const_decl()
        elif tok_type == TokenType.ENUM:
            return self.parse_enum_decl()
        elif tok_type in (TokenType.IMPORT, TokenType.FROM):
            return self.parse_import_decl()
        elif tok_type == TokenType.SWITCH:
            return self.parse_switch_stmt()
        elif tok_type == TokenType.IF:
            return self.parse_if_stmt()
        elif tok_type == TokenType.WHILE:
            return self.parse_while_stmt()
        elif tok_type == TokenType.REPEAT:
            return self.parse_repeat_stmt()
        elif tok_type == TokenType.DO:
            return self.parse_do_while_stmt()
        elif tok_type == TokenType.FOR:
            return self.parse_for_stmt()
        elif tok_type == TokenType.RETURN:
            return self.parse_return_stmt()
        elif tok_type == TokenType.BREAK:
            return self.parse_break_stmt()
        elif tok_type == TokenType.CONTINUE:
            return self.parse_continue_stmt()
        elif tok_type == TokenType.LBRACE:
            return self.parse_block()
        elif tok_type == TokenType.STAR:
            return self.parse_deref_assign_stmt()
        elif tok_type == TokenType.IDENTIFIER:
            if self.peek().type == TokenType.ASSIGN:
                return self.parse_assign_stmt()
            elif self.peek().type in (TokenType.DOT, TokenType.ARROW, TokenType.LBRACKET):
                return self.parse_postfix_assign_or_expr_stmt()
            else:
                return self.parse_expr_stmt()
        else:
            return self.parse_expr_stmt()

    def parse_block(self) -> Block:
        self.expect(TokenType.LBRACE, "Expected '{'")
        stmts: List[Stmt] = []
        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            stmts.append(self.parse_statement())
        self.expect(TokenType.RBRACE, "Expected '}'")
        return Block(statements=stmts)

    def parse_if_stmt(self) -> IfStmt:
        self.expect(TokenType.IF)
        condition = self.parse_expression()
        then_branch = self.parse_block()

        else_branch: Optional[Stmt] = None
        if self.match(TokenType.ELSE):
            if self.current_token().type == TokenType.IF:
                else_branch = self.parse_if_stmt()
            else:
                else_branch = self.parse_block()

        return IfStmt(condition=condition, then_branch=then_branch, else_branch=else_branch)

    def parse_switch_stmt(self) -> SwitchStmt:
        self.expect(TokenType.SWITCH)
        has_paren = self.match(TokenType.LPAREN)
        expr = self.parse_expression()
        if has_paren:
            self.expect(TokenType.RPAREN, "Expected ')' after switch expression")
        self.expect(TokenType.LBRACE, "Expected '{' to start switch body")
        cases: List[CaseClause] = []
        default_body: Optional[List[Stmt]] = None

        while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
            if self.match(TokenType.CASE):
                case_vals: List[Expr] = [self.parse_expression()]
                while self.match(TokenType.COMMA):
                    case_vals.append(self.parse_expression())
                self.expect(TokenType.COLON, "Expected ':' after case value")
                case_stmts: List[Stmt] = []
                while self.current_token().type not in (TokenType.CASE, TokenType.DEFAULT, TokenType.RBRACE, TokenType.EOF):
                    case_stmts.append(self.parse_statement())
                cases.append(CaseClause(values=case_vals, body=case_stmts))
            elif self.match(TokenType.DEFAULT):
                self.expect(TokenType.COLON, "Expected ':' after 'default'")
                default_stmts: List[Stmt] = []
                while self.current_token().type not in (TokenType.CASE, TokenType.DEFAULT, TokenType.RBRACE, TokenType.EOF):
                    default_stmts.append(self.parse_statement())
                default_body = default_stmts
            else:
                tok = self.current_token()
                raise ParserError(f"Expected 'case' or 'default' inside switch, found {tok.type.name}", tok)

        self.expect(TokenType.RBRACE, "Expected '}' after switch body")
        return SwitchStmt(expr=expr, cases=cases, default_body=default_body)

    def parse_while_stmt(self) -> WhileStmt:
        self.expect(TokenType.WHILE)
        condition = self.parse_expression()
        body = self.parse_block()
        return WhileStmt(condition=condition, body=body)

    def parse_repeat_stmt(self) -> RepeatStmt:
        self.expect(TokenType.REPEAT)
        has_paren = self.match(TokenType.LPAREN)
        count = self.parse_expression()
        if has_paren:
            self.expect(TokenType.RPAREN, "Expected ')' after repeat count")
        body = self.parse_block()
        return RepeatStmt(count=count, body=body)

    def parse_do_while_stmt(self) -> DoWhileStmt:
        self.expect(TokenType.DO)
        body = self.parse_block()
        self.expect(TokenType.WHILE, "Expected 'while' after 'do' body")
        condition = self.parse_expression()
        self.match(TokenType.SEMICOLON)
        return DoWhileStmt(body=body, condition=condition)

    def parse_for_stmt(self) -> Stmt:
        self.expect(TokenType.FOR)
        has_paren = self.match(TokenType.LPAREN)

        # Check for for-each loop: for item in start..end { body }
        if self.current_token().type == TokenType.IDENTIFIER and self.peek().type == TokenType.IN:
            item_tok = self.advance()  # item
            self.advance()  # in
            start_expr = self.parse_expression()
            self.expect(TokenType.DOT_DOT, "Expected '..' in range for-each loop")
            end_expr = self.parse_expression()
            if has_paren:
                self.expect(TokenType.RPAREN, "Expected ')' after for-each range")
            body = self.parse_block()
            return ForEachStmt(item_name=item_tok.value, start=start_expr, end=end_expr, body=body)

        # C-style for loop: for (init; cond; update) { body }
        init_stmt: Optional[Stmt] = None
        if self.current_token().type == TokenType.LET:
            init_stmt = self.parse_var_decl()
        elif self.current_token().type == TokenType.IDENTIFIER and self.peek().type == TokenType.ASSIGN:
            init_stmt = self.parse_assign_stmt()
        elif self.match(TokenType.SEMICOLON):
            init_stmt = None
        else:
            init_stmt = self.parse_expr_stmt()

        # Condition
        cond_expr: Optional[Expr] = None
        if self.current_token().type != TokenType.SEMICOLON:
            cond_expr = self.parse_expression()
        self.expect(TokenType.SEMICOLON, "Expected ';' after for loop condition")

        # Update clause
        update_stmt: Optional[Stmt] = None
        if self.current_token().type not in (TokenType.RPAREN, TokenType.LBRACE):
            if self.current_token().type == TokenType.IDENTIFIER and self.peek().type == TokenType.ASSIGN:
                name_tok = self.advance()
                self.advance()  # =
                val = self.parse_expression()
                update_stmt = AssignStmt(name=name_tok.value, value=val)
            elif self.current_token().type == TokenType.IDENTIFIER and self.peek().type == TokenType.LBRACKET:
                name_tok = self.advance()
                self.advance()  # [
                idx_expr = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after array index")
                self.expect(TokenType.ASSIGN, "Expected '=' in array assignment")
                val = self.parse_expression()
                update_stmt = IndexAssignStmt(array=IdentifierExpr(name=name_tok.value), index=idx_expr, value=val)
            else:
                expr = self.parse_expression()
                update_stmt = ExprStmt(expr=expr)

        if has_paren:
            self.expect(TokenType.RPAREN, "Expected ')' after for clauses")

        body = self.parse_block()
        return ForStmt(init=init_stmt, condition=cond_expr, update=update_stmt, body=body)

    def parse_return_stmt(self) -> ReturnStmt:
        self.expect(TokenType.RETURN)
        value: Optional[Expr] = None
        if self.current_token().type not in (TokenType.SEMICOLON, TokenType.EOF):
            value = self.parse_expression()
        self.expect_semicolon("Expected ';' after return statement")
        return ReturnStmt(value=value)

    def parse_break_stmt(self) -> BreakStmt:
        self.expect(TokenType.BREAK)
        self.expect_semicolon("Expected ';' after break statement")
        return BreakStmt()

    def parse_continue_stmt(self) -> ContinueStmt:
        self.expect(TokenType.CONTINUE)
        self.expect_semicolon("Expected ';' after continue statement")
        return ContinueStmt()

    def parse_assign_stmt(self) -> AssignStmt:
        name_tok = self.expect(TokenType.IDENTIFIER)
        self.expect(TokenType.ASSIGN)
        expr = self.parse_expression()
        self.expect_semicolon("Expected ';' after assignment")
        return AssignStmt(name=name_tok.value, value=expr)

    def parse_postfix_assign_or_expr_stmt(self) -> Stmt:
        name_tok = self.expect(TokenType.IDENTIFIER)
        expr: Expr = IdentifierExpr(name=name_tok.value)

        while True:
            if self.match(TokenType.LBRACKET):
                sub_idx = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after array index")
                expr = IndexExpr(array=expr, index=sub_idx)
            elif self.match(TokenType.DOT):
                mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '.'")
                expr = MemberAccessExpr(object=expr, member=mem_tok.value)
            elif self.match(TokenType.ARROW):
                mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '->'")
                expr = IndirectMemberAccessExpr(object=expr, member=mem_tok.value)
            elif self.current_token().type == TokenType.LBRACE and isinstance(expr, (MemberAccessExpr, ScopeAccessExpr)):
                if self.peek().type == TokenType.RBRACE or (self.peek().type == TokenType.IDENTIFIER and self.peek(2).type == TokenType.COLON):
                    self.advance()  # consume '{'
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    if isinstance(expr, ScopeAccessExpr):
                        s_name = f"{expr.scope}::{expr.member}"
                    elif isinstance(expr, MemberAccessExpr) and isinstance(expr.object, IdentifierExpr):
                        s_name = f"{expr.object.name}.{expr.member}"
                    else:
                        raise ParserError("Invalid struct name in initializer", self.current_token())
                    expr = StructInitExpr(struct_name=s_name, field_inits=field_inits)
                else:
                    break
            elif self._is_generic_instantiation() and isinstance(expr, (IdentifierExpr, MemberAccessExpr, IndirectMemberAccessExpr, ScopeAccessExpr)):
                t_args = self._parse_generic_type_args()
                if self.match(TokenType.LPAREN):
                    args = []
                    if self.current_token().type != TokenType.RPAREN:
                        while True:
                            args.append(self.parse_expression())
                            if not self.match(TokenType.COMMA):
                                break
                    self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                    if isinstance(expr, MemberAccessExpr):
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=False, type_args=t_args)
                    elif isinstance(expr, IndirectMemberAccessExpr):
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=True, type_args=t_args)
                    elif isinstance(expr, ScopeAccessExpr):
                        expr = CallExpr(callee=f"{expr.scope}_{expr.member}", args=args, type_args=t_args)
                    elif isinstance(expr, IdentifierExpr):
                        expr = CallExpr(callee=expr.name, args=args, type_args=t_args)
                elif self.match(TokenType.LBRACE):
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    s_name = expr.name if isinstance(expr, IdentifierExpr) else str(expr)
                    expr = StructInitExpr(struct_name=s_name, field_inits=field_inits, type_args=t_args)
            elif self.match(TokenType.LPAREN):
                args: List[Expr] = []
                if self.current_token().type != TokenType.RPAREN:
                    while True:
                        args.append(self.parse_expression())
                        if not self.match(TokenType.COMMA):
                            break
                self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                if isinstance(expr, MemberAccessExpr):
                    if isinstance(expr.object, IdentifierExpr) and expr.object.name in self.known_types:
                        expr = CallExpr(callee=f"{expr.object.name}_{expr.member}", args=args)
                    else:
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=False)
                elif isinstance(expr, IndirectMemberAccessExpr):
                    expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=True)
                elif isinstance(expr, ScopeAccessExpr):
                    expr = CallExpr(callee=f"{expr.scope}_{expr.member}", args=args)
                elif isinstance(expr, IdentifierExpr):
                    expr = CallExpr(callee=expr.name, args=args)
                else:
                    raise ParserError("Expression cannot be called as a method", self.current_token())
            else:
                break

        if self.match(TokenType.ASSIGN):
            if isinstance(expr, IndexExpr):
                val_expr = self.parse_expression()
                self.expect_semicolon("Expected ';' after assignment")
                return IndexAssignStmt(array=expr.array, index=expr.index, value=val_expr)
            elif isinstance(expr, MemberAccessExpr) and isinstance(expr.object, IdentifierExpr):
                val_expr = self.parse_expression()
                self.expect_semicolon("Expected ';' after assignment")
                return MemberAssignStmt(object_name=expr.object.name, member=expr.member, value=val_expr)
            elif isinstance(expr, IndirectMemberAccessExpr) and isinstance(expr.object, IdentifierExpr):
                val_expr = self.parse_expression()
                self.expect_semicolon("Expected ';' after assignment")
                return IndirectMemberAssignStmt(object_name=expr.object.name, member=expr.member, value=val_expr)
            else:
                raise ParserError("Invalid lvalue for assignment", self.current_token())

        self.expect_semicolon("Expected ';' after expression")
        return ExprStmt(expr=expr)

    def parse_member_assign_stmt(self) -> MemberAssignStmt:
        obj_tok = self.expect(TokenType.IDENTIFIER)
        self.expect(TokenType.DOT)
        mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '.'")
        self.expect(TokenType.ASSIGN)
        expr = self.parse_expression()
        self.expect_semicolon("Expected ';' after member assignment")
        return MemberAssignStmt(object_name=obj_tok.value, member=mem_tok.value, value=expr)

    def parse_deref_assign_stmt(self) -> Stmt:
        self.expect(TokenType.STAR)
        ptr_expr = self.parse_unary()
        self.expect(TokenType.ASSIGN, "Expected '=' after pointer dereference")
        expr = self.parse_expression()
        self.expect_semicolon("Expected ';' after assignment")
        return DerefAssignStmt(pointer=ptr_expr, value=expr)

    def parse_indirect_member_assign_stmt(self) -> Stmt:
        obj_tok = self.expect(TokenType.IDENTIFIER)
        self.expect(TokenType.ARROW)
        mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '->'")
        self.expect(TokenType.ASSIGN)
        expr = self.parse_expression()
        self.expect_semicolon("Expected ';' after indirect member assignment")
        return IndirectMemberAssignStmt(object_name=obj_tok.value, member=mem_tok.value, value=expr)

    def parse_expr_stmt(self) -> ExprStmt:
        expr = self.parse_expression()
        self.expect_semicolon("Expected ';' after expression")
        return ExprStmt(expr=expr)

    # -----------------------------------------------------
    # Expressions (Precedence climbing)
    # -----------------------------------------------------

    def parse_expression(self) -> Expr:
        return self.parse_logical_or()

    def parse_logical_or(self) -> Expr:
        expr = self.parse_logical_and()
        while self.match(TokenType.OR_OR):
            right = self.parse_logical_and()
            expr = BinaryOp(left=expr, operator="||", right=right)
        return expr

    def parse_logical_and(self) -> Expr:
        expr = self.parse_bitwise_or()
        while self.match(TokenType.AND_AND):
            right = self.parse_bitwise_or()
            expr = BinaryOp(left=expr, operator="&&", right=right)
        return expr

    def parse_bitwise_or(self) -> Expr:
        expr = self.parse_bitwise_xor()
        while self.match(TokenType.PIPE):
            right = self.parse_bitwise_xor()
            expr = BinaryOp(left=expr, operator="|", right=right)
        return expr

    def parse_bitwise_xor(self) -> Expr:
        expr = self.parse_bitwise_and()
        while self.match(TokenType.CARET):
            right = self.parse_bitwise_and()
            expr = BinaryOp(left=expr, operator="^", right=right)
        return expr

    def parse_bitwise_and(self) -> Expr:
        expr = self.parse_equality()
        while self.match(TokenType.AMP):
            right = self.parse_equality()
            expr = BinaryOp(left=expr, operator="&", right=right)
        return expr

    def parse_equality(self) -> Expr:
        expr = self.parse_relational()
        while self.current_token().type in (TokenType.EQ, TokenType.NOT_EQ):
            op_tok = self.advance()
            right = self.parse_relational()
            expr = BinaryOp(left=expr, operator=op_tok.value, right=right)
        return expr

    def parse_relational(self) -> Expr:
        expr = self.parse_shift()
        while self.current_token().type in (TokenType.LT, TokenType.LTE, TokenType.GT, TokenType.GTE):
            op_tok = self.advance()
            right = self.parse_shift()
            expr = BinaryOp(left=expr, operator=op_tok.value, right=right)
        return expr

    def parse_shift(self) -> Expr:
        expr = self.parse_additive()
        while self.current_token().type in (TokenType.SHL, TokenType.SHR):
            op_tok = self.advance()
            right = self.parse_additive()
            expr = BinaryOp(left=expr, operator=op_tok.value, right=right)
        return expr

    def parse_additive(self) -> Expr:
        expr = self.parse_multiplicative()
        while self.current_token().type in (TokenType.PLUS, TokenType.MINUS):
            op_tok = self.advance()
            right = self.parse_multiplicative()
            expr = BinaryOp(left=expr, operator=op_tok.value, right=right)
        return expr

    def parse_multiplicative(self) -> Expr:
        expr = self.parse_unary()
        while self.current_token().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op_tok = self.advance()
            right = self.parse_unary()
            expr = BinaryOp(left=expr, operator=op_tok.value, right=right)
        return expr

    def parse_unary(self) -> Expr:
        tok_type = self.current_token().type
        if tok_type in (TokenType.MINUS, TokenType.BANG, TokenType.TILDE):
            op_tok = self.advance()
            op_str = "!" if op_tok.type == TokenType.BANG else op_tok.value
            operand = self.parse_unary()
            return UnaryOp(operator=op_str, operand=operand)
        elif tok_type == TokenType.AMP:
            self.advance()
            operand = self.parse_unary()
            return AddressOfExpr(operand=operand)
        elif tok_type == TokenType.STAR:
            self.advance()
            operand = self.parse_unary()
            return DerefExpr(operand=operand)
        return self.parse_postfix()

    def parse_postfix(self) -> Expr:
        expr = self.parse_primary()
        while True:
            if self.match(TokenType.COLON_COLON):
                mem_tok = self.expect(TokenType.IDENTIFIER, "Expected identifier after '::'")
                if isinstance(expr, IdentifierExpr):
                    expr = ScopeAccessExpr(scope=expr.name, member=mem_tok.value)
                else:
                    raise ParserError("Expected identifier before '::'", mem_tok)
            elif self.match(TokenType.DOT):
                mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '.'")
                expr = MemberAccessExpr(object=expr, member=mem_tok.value)
            elif self.match(TokenType.ARROW):
                mem_tok = self.expect(TokenType.IDENTIFIER, "Expected member name after '->'")
                expr = IndirectMemberAccessExpr(object=expr, member=mem_tok.value)
            elif self.match(TokenType.LBRACKET):
                idx_expr = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after array index")
                expr = IndexExpr(array=expr, index=idx_expr)
            elif self.match(TokenType.AS):
                target_type = self.parse_type()
                expr = CastExpr(expr=expr, target_type=target_type)
            elif self.current_token().type == TokenType.LBRACE and isinstance(expr, (MemberAccessExpr, ScopeAccessExpr)):
                if self.peek().type == TokenType.RBRACE or (self.peek().type == TokenType.IDENTIFIER and self.peek(2).type == TokenType.COLON):
                    self.advance()  # consume '{'
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    if isinstance(expr, ScopeAccessExpr):
                        s_name = f"{expr.scope}::{expr.member}"
                    elif isinstance(expr, MemberAccessExpr) and isinstance(expr.object, IdentifierExpr):
                        s_name = f"{expr.object.name}.{expr.member}"
                    else:
                        raise ParserError("Invalid struct name in initializer", self.current_token())
                    expr = StructInitExpr(struct_name=s_name, field_inits=field_inits)
                else:
                    break
            elif self._is_generic_instantiation() and isinstance(expr, (IdentifierExpr, MemberAccessExpr, IndirectMemberAccessExpr, ScopeAccessExpr)):
                t_args = self._parse_generic_type_args()
                if self.match(TokenType.LPAREN):
                    args = []
                    if self.current_token().type != TokenType.RPAREN:
                        while True:
                            args.append(self.parse_expression())
                            if not self.match(TokenType.COMMA):
                                break
                    self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                    if isinstance(expr, MemberAccessExpr):
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=False, type_args=t_args)
                    elif isinstance(expr, IndirectMemberAccessExpr):
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=True, type_args=t_args)
                    elif isinstance(expr, ScopeAccessExpr):
                        expr = CallExpr(callee=f"{expr.scope}_{expr.member}", args=args, type_args=t_args)
                    elif isinstance(expr, IdentifierExpr):
                        expr = CallExpr(callee=expr.name, args=args, type_args=t_args)
                elif self.match(TokenType.LBRACE):
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    s_name = expr.name if isinstance(expr, IdentifierExpr) else str(expr)
                    expr = StructInitExpr(struct_name=s_name, field_inits=field_inits, type_args=t_args)
            elif self.match(TokenType.LPAREN):
                args: List[Expr] = []
                if self.current_token().type != TokenType.RPAREN:
                    while True:
                        args.append(self.parse_expression())
                        if not self.match(TokenType.COMMA):
                            break
                self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                if isinstance(expr, MemberAccessExpr):
                    if isinstance(expr.object, IdentifierExpr) and expr.object.name in self.known_types:
                        expr = CallExpr(callee=f"{expr.object.name}_{expr.member}", args=args)
                    else:
                        expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=False)
                elif isinstance(expr, IndirectMemberAccessExpr):
                    expr = MethodCallExpr(object=expr.object, method=expr.member, args=args, is_indirect=True)
                elif isinstance(expr, ScopeAccessExpr):
                    expr = CallExpr(callee=f"{expr.scope}_{expr.member}", args=args)
                elif isinstance(expr, IdentifierExpr):
                    expr = CallExpr(callee=expr.name, args=args)
                else:
                    raise ParserError("Expression cannot be called as a function or method", self.current_token())
            else:
                break
        return expr

    def parse_primary(self) -> Expr:
        tok = self.current_token()

        if self.match(TokenType.LBRACKET):
            if self.match(TokenType.RBRACKET):
                return ArrayLiteralExpr(elements=[])
            first_expr = self.parse_expression()
            if self.match(TokenType.SEMICOLON):
                count_expr = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']' after repeat count")
                return ArrayRepeatInitExpr(value=first_expr, count=count_expr)
            else:
                elements = [first_expr]
                while self.match(TokenType.COMMA):
                    if self.current_token().type == TokenType.RBRACKET:
                        break
                    elements.append(self.parse_expression())
                self.expect(TokenType.RBRACKET, "Expected ']' after array elements")
                return ArrayLiteralExpr(elements=elements)

        if self.match(TokenType.SIZEOF):
            self.expect(TokenType.LPAREN, "Expected '(' after sizeof")
            is_type = False
            if self.current_token().type == TokenType.STAR:
                p = self.pos
                while p < len(self.tokens) and self.tokens[p].type == TokenType.STAR:
                    p += 1
                if p < len(self.tokens):
                    tok_after = self.tokens[p]
                    if tok_after.type == TokenType.IDENTIFIER and tok_after.value in self.known_types:
                        is_type = True
            elif self.current_token().type == TokenType.LBRACKET:
                p = self.pos + 1
                has_semicolon = False
                while p < len(self.tokens) and self.tokens[p].type not in (TokenType.RBRACKET, TokenType.EOF):
                    if self.tokens[p].type == TokenType.SEMICOLON:
                        has_semicolon = True
                        break
                    p += 1
                if has_semicolon:
                    is_type = True
            elif self.current_token().type == TokenType.IDENTIFIER:
                if self.current_token().value in self.known_types and self.peek().type == TokenType.RPAREN:
                    is_type = True

            if is_type:
                t_name = self.parse_type()
                self.expect(TokenType.RPAREN, "Expected ')' after sizeof type")
                return SizeofExpr(type_name=t_name)
            else:
                expr = self.parse_expression()
                self.expect(TokenType.RPAREN, "Expected ')' after sizeof expression")
                return SizeofExpr(expr=expr)

        if self.match(TokenType.NULL):
            return NullLiteral()
        if self.match(TokenType.INTEGER):
            return IntegerLiteral(value=tok.value)
        if self.match(TokenType.FLOAT):
            return FloatLiteral(value=tok.value, is_double=getattr(tok, "is_double", True))
        if self.match(TokenType.CHAR):
            return CharLiteral(value=tok.value)
        if self.match(TokenType.TRUE, TokenType.FALSE):
            return BooleanLiteral(value=tok.value)
        if self.match(TokenType.STRING):
            return StringLiteral(value=tok.value)
        if self.match(TokenType.LPAREN):
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN, "Expected ')' after grouped expression")
            return expr

        if self.match(TokenType.IDENTIFIER):
            # Check for generic function call or generic struct initializer:
            if self._is_generic_instantiation():
                t_args = self._parse_generic_type_args()
                if self.match(TokenType.LPAREN):
                    args: List[Expr] = []
                    if self.current_token().type != TokenType.RPAREN:
                        while True:
                            args.append(self.parse_expression())
                            if not self.match(TokenType.COMMA):
                                break
                    self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                    return CallExpr(callee=tok.value, args=args, type_args=t_args)
                elif self.match(TokenType.LBRACE):
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    return StructInitExpr(struct_name=tok.value, field_inits=field_inits, type_args=t_args)

            # Check for function call
            if self.match(TokenType.LPAREN):
                args: List[Expr] = []
                if self.current_token().type != TokenType.RPAREN:
                    while True:
                        args.append(self.parse_expression())
                        if not self.match(TokenType.COMMA):
                            break
                self.expect(TokenType.RPAREN, "Expected ')' after call arguments")
                return CallExpr(callee=tok.value, args=args)

            # Check for struct initializer: Point { x: 1, y: 2 }
            if self.current_token().type == TokenType.LBRACE:
                if self.peek().type == TokenType.RBRACE or (self.peek().type == TokenType.IDENTIFIER and self.peek(2).type == TokenType.COLON):
                    self.advance()  # consume '{'
                    field_inits: List[tuple[str, Expr]] = []
                    while self.current_token().type not in (TokenType.RBRACE, TokenType.EOF):
                        f_name = self.expect(TokenType.IDENTIFIER, "Expected field name in struct initializer").value
                        self.expect(TokenType.COLON, "Expected ':' after field name")
                        f_val = self.parse_expression()
                        field_inits.append((f_name, f_val))
                        if not self.match(TokenType.COMMA):
                            self.match(TokenType.SEMICOLON)
                    self.expect(TokenType.RBRACE, "Expected '}' after struct initializer")
                    return StructInitExpr(struct_name=tok.value, field_inits=field_inits)

            return IdentifierExpr(name=tok.value)

        raise ParserError(f"Unexpected token in expression: {tok.type.name}", tok)
