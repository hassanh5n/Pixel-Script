"""
PixelScript Parser - Phase 2: Syntax Analysis
CS4031 Compiler Construction - Spring 2026

Grammar (EBNF):
  program        ::= statement* EOF
  statement      ::= canvas_decl | color_decl | brush_def | loop_stmt
                   | if_stmt | plot_call | func_call | mirror_stmt | return_stmt
  canvas_decl    ::= 'canvas' expr ',' expr
  color_decl     ::= 'color' IDENTIFIER '=' color_lit
  brush_def      ::= 'brush' IDENTIFIER '(' params? ')' body 'end'
  loop_stmt      ::= 'loop' IDENTIFIER 'from' expr 'to' expr ('step' expr)? body 'end'
  if_stmt        ::= 'if' expr 'then' body ('else' body)? 'end'
  plot_call      ::= 'plot' '(' expr ',' expr ',' expr ')'
  func_call      ::= IDENTIFIER '(' args? ')'
  mirror_stmt    ::= ('mirror_h' | 'mirror_v') body 'end'
  return_stmt    ::= 'return' expr?
  body           ::= NEWLINE statement*
  expr           ::= comparison
  comparison     ::= addition (( '==' | '!=' | '<' | '>' | '<=' | '>=' ) addition)*
  addition       ::= multiplication (( '+' | '-' ) multiplication)*
  multiplication ::= unary (( '*' | '/' ) unary)*
  unary          ::= '-' unary | primary
  primary        ::= INTEGER | FLOAT | COLOR_LIT | IDENTIFIER | func_call
                   | '(' expr ')'
"""

from typing import List, Optional
from .lexer import Token, TokenType, Lexer, LexerError
from .ast_nodes import *


class ParseError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"[Parse Error] Line {line}, Col {col}: {msg}")
        self.line = line
        self.col = col


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = [t for t in tokens if t.type != TokenType.NEWLINE]
        self._add_newlines_back(tokens)
        self.pos = 0
        # Keep original token list with NEWLINEs for body parsing
        self._orig = tokens
        self._op = 0

    def _add_newlines_back(self, tokens):
        """Rebuild token list keeping NEWLINEs only for body parsing."""
        self.full_tokens = tokens
        self.fpos = 0

    # ── Helpers ─────────────────────────────────────────────────
    def _peek(self) -> Token:
        while self.fpos < len(self.full_tokens) and \
              self.full_tokens[self.fpos].type == TokenType.NEWLINE:
            self.fpos += 1
        if self.fpos >= len(self.full_tokens):
            return Token(TokenType.EOF, None, 0, 0)
        return self.full_tokens[self.fpos]

    def _peek_raw(self) -> Token:
        if self.fpos >= len(self.full_tokens):
            return Token(TokenType.EOF, None, 0, 0)
        return self.full_tokens[self.fpos]

    def _advance(self) -> Token:
        while self.fpos < len(self.full_tokens) and \
              self.full_tokens[self.fpos].type == TokenType.NEWLINE:
            self.fpos += 1
        tok = self.full_tokens[self.fpos]
        self.fpos += 1
        return tok

    def _skip_newlines(self):
        while self.fpos < len(self.full_tokens) and \
              self.full_tokens[self.fpos].type == TokenType.NEWLINE:
            self.fpos += 1

    def _expect(self, ttype: TokenType) -> Token:
        tok = self._peek()
        if tok.type != ttype:
            raise ParseError(
                f"Expected {ttype.name}, got {tok.type.name} ({tok.value!r})",
                tok.line, tok.col
            )
        return self._advance()

    def _match(self, *types) -> bool:
        return self._peek().type in types

    # ── Body Parsing ─────────────────────────────────────────────
    BODY_TERMINATORS = {TokenType.END, TokenType.ELSE, TokenType.EOF}

    def _parse_body(self) -> List[ASTNode]:
        stmts = []
        self._skip_newlines()
        while self._peek().type not in self.BODY_TERMINATORS:
            stmts.append(self._parse_statement())
            self._skip_newlines()
        return stmts

    # ── Program ──────────────────────────────────────────────────
    def parse(self) -> Program:
        stmts = []
        self._skip_newlines()
        while self._peek().type != TokenType.EOF:
            stmts.append(self._parse_statement())
            self._skip_newlines()
        return Program(statements=stmts)

    # ── Statements ───────────────────────────────────────────────
    def _parse_statement(self) -> ASTNode:
        tok = self._peek()
        if tok.type == TokenType.CANVAS:
            return self._parse_canvas()
        elif tok.type == TokenType.COLOR:
            return self._parse_color()
        elif tok.type == TokenType.BRUSH:
            return self._parse_brush()
        elif tok.type == TokenType.LOOP:
            return self._parse_loop()
        elif tok.type == TokenType.IF:
            return self._parse_if()
        elif tok.type == TokenType.PLOT:
            return self._parse_plot()
        elif tok.type == TokenType.MIRROR_H:
            return self._parse_mirror('H')
        elif tok.type == TokenType.MIRROR_V:
            return self._parse_mirror('V')
        elif tok.type == TokenType.RETURN:
            return self._parse_return()
        elif tok.type == TokenType.IDENTIFIER:
            return self._parse_func_call_stmt()
        else:
            raise ParseError(f"Unexpected token {tok.type.name} ({tok.value!r})", tok.line, tok.col)

    def _parse_canvas(self) -> CanvasDecl:
        tok = self._advance()
        w = self._parse_expr()
        self._expect(TokenType.COMMA)
        h = self._parse_expr()
        return CanvasDecl(width=w, height=h, line=tok.line)

    def _parse_color(self) -> ColorDecl:
        tok = self._advance()
        name_tok = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.ASSIGN)
        color = self._expect(TokenType.COLOR_LIT)
        return ColorDecl(name=name_tok.value, value=ColorLiteral(color.value, color.line), line=tok.line)

    def _parse_brush(self) -> BrushDef:
        tok = self._advance()
        name_tok = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.LPAREN)
        params = []
        if not self._match(TokenType.RPAREN):
            params.append(self._expect(TokenType.IDENTIFIER).value)
            while self._match(TokenType.COMMA):
                self._advance()
                params.append(self._expect(TokenType.IDENTIFIER).value)
        self._expect(TokenType.RPAREN)
        body = self._parse_body()
        self._expect(TokenType.END)
        return BrushDef(name=name_tok.value, params=params, body=body, line=tok.line)

    def _parse_loop(self) -> LoopStmt:
        tok = self._advance()
        var = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.FROM)
        start = self._parse_expr()
        self._expect(TokenType.TO)
        end = self._parse_expr()
        step = None
        if self._match(TokenType.STEP):
            self._advance()
            step = self._parse_expr()
        body = self._parse_body()
        self._expect(TokenType.END)
        return LoopStmt(var=var, start=start, end=end, step=step, body=body, line=tok.line)

    def _parse_if(self) -> IfStmt:
        tok = self._advance()
        cond = self._parse_expr()
        self._expect(TokenType.THEN)
        then_body = self._parse_body()
        else_body = []
        if self._match(TokenType.ELSE):
            self._advance()
            else_body = self._parse_body()
        self._expect(TokenType.END)
        return IfStmt(condition=cond, then_body=then_body, else_body=else_body, line=tok.line)

    def _parse_plot(self) -> PlotStmt:
        tok = self._advance()
        self._expect(TokenType.LPAREN)
        x = self._parse_expr()
        self._expect(TokenType.COMMA)
        y = self._parse_expr()
        self._expect(TokenType.COMMA)
        color = self._parse_expr()
        self._expect(TokenType.RPAREN)
        return PlotStmt(x=x, y=y, color=color, line=tok.line)

    def _parse_mirror(self, direction: str) -> ASTNode:
        tok = self._advance()
        body = self._parse_body()
        self._expect(TokenType.END)
        if direction == 'H':
            return MirrorH(body=body, line=tok.line)
        return MirrorV(body=body, line=tok.line)

    def _parse_return(self) -> ReturnStmt:
        tok = self._advance()
        val = None
        if not self._match(TokenType.NEWLINE, TokenType.EOF, TokenType.END):
            val = self._parse_expr()
        return ReturnStmt(value=val, line=tok.line)

    def _parse_func_call_stmt(self) -> FunctionCall:
        name_tok = self._advance()
        self._expect(TokenType.LPAREN)
        args = self._parse_args()
        self._expect(TokenType.RPAREN)
        return FunctionCall(name=name_tok.value, args=args, line=name_tok.line)

    def _parse_args(self) -> List[ASTNode]:
        args = []
        if not self._match(TokenType.RPAREN):
            args.append(self._parse_expr())
            while self._match(TokenType.COMMA):
                self._advance()
                args.append(self._parse_expr())
        return args

    # ── Expressions ──────────────────────────────────────────────
    CMP_OPS = {
        TokenType.EQ: '==', TokenType.NEQ: '!=',
        TokenType.LT: '<',  TokenType.GT: '>',
        TokenType.LTE: '<=', TokenType.GTE: '>=',
    }

    def _parse_expr(self) -> ASTNode:
        return self._parse_comparison()

    def _parse_comparison(self) -> ASTNode:
        left = self._parse_addition()
        while self._peek().type in self.CMP_OPS:
            op_tok = self._advance()
            right = self._parse_addition()
            left = BinaryOp(op=self.CMP_OPS[op_tok.type], left=left, right=right, line=op_tok.line)
        return left

    def _parse_addition(self) -> ASTNode:
        left = self._parse_multiplication()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            op_tok = self._advance()
            right = self._parse_multiplication()
            left = BinaryOp(op=op_tok.value, left=left, right=right, line=op_tok.line)
        return left

    def _parse_multiplication(self) -> ASTNode:
        left = self._parse_unary()
        while self._match(TokenType.STAR, TokenType.SLASH):
            op_tok = self._advance()
            right = self._parse_unary()
            left = BinaryOp(op=op_tok.value, left=left, right=right, line=op_tok.line)
        return left

    def _parse_unary(self) -> ASTNode:
        if self._match(TokenType.MINUS):
            op_tok = self._advance()
            return UnaryOp(op='-', operand=self._parse_unary(), line=op_tok.line)
        return self._parse_primary()

    def _parse_primary(self) -> ASTNode:
        tok = self._peek()
        if tok.type == TokenType.INTEGER:
            self._advance()
            return NumberLiteral(value=tok.value, line=tok.line)
        elif tok.type == TokenType.FLOAT:
            self._advance()
            return NumberLiteral(value=tok.value, line=tok.line)
        elif tok.type == TokenType.COLOR_LIT:
            self._advance()
            return ColorLiteral(value=tok.value, line=tok.line)
        elif tok.type == TokenType.IDENTIFIER:
            # Look ahead for function call
            saved = self.fpos
            self._advance()
            if self._peek().type == TokenType.LPAREN:
                self._advance()
                args = self._parse_args()
                self._expect(TokenType.RPAREN)
                return FunctionCall(name=tok.value, args=args, line=tok.line)
            return Identifier(name=tok.value, line=tok.line)
        elif tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expr()
            self._expect(TokenType.RPAREN)
            return expr
        else:
            raise ParseError(
                f"Unexpected token in expression: {tok.type.name} ({tok.value!r})",
                tok.line, tok.col
            )
