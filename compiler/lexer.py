"""
PixelScript Lexer - Phase 1: Lexical Analysis
CS4031 Compiler Construction - Spring 2026
Team: Aaqib Al Amin, Suhaib Raza, Hassan Nafees
"""

import re
from enum import Enum, auto
from dataclasses import dataclass
from typing import List


class TokenType(Enum):
    INTEGER     = auto()
    FLOAT       = auto()
    COLOR_LIT   = auto()
    IDENTIFIER  = auto()
    CANVAS      = auto()
    COLOR       = auto()
    BRUSH       = auto()
    LOOP        = auto()
    FROM        = auto()
    TO          = auto()
    STEP        = auto()
    IF          = auto()
    THEN        = auto()
    ELSE        = auto()
    END         = auto()
    RETURN      = auto()
    MIRROR_H    = auto()
    MIRROR_V    = auto()
    PLOT        = auto()
    PLUS        = auto()
    MINUS       = auto()
    STAR        = auto()
    SLASH       = auto()
    ASSIGN      = auto()
    EQ          = auto()
    NEQ         = auto()
    LT          = auto()
    GT          = auto()
    LTE         = auto()
    GTE         = auto()
    LPAREN      = auto()
    RPAREN      = auto()
    COMMA       = auto()
    NEWLINE     = auto()
    EOF         = auto()


KEYWORDS = {
    'canvas':   TokenType.CANVAS,
    'color':    TokenType.COLOR,
    'brush':    TokenType.BRUSH,
    'loop':     TokenType.LOOP,
    'from':     TokenType.FROM,
    'to':       TokenType.TO,
    'step':     TokenType.STEP,
    'if':       TokenType.IF,
    'then':     TokenType.THEN,
    'else':     TokenType.ELSE,
    'end':      TokenType.END,
    'return':   TokenType.RETURN,
    'mirror_h': TokenType.MIRROR_H,
    'mirror_v': TokenType.MIRROR_V,
    'plot':     TokenType.PLOT,
}


@dataclass
class Token:
    type: TokenType
    value: object
    line: int
    col: int

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, L{self.line}:C{self.col})"


class LexerError(Exception):
    def __init__(self, msg, line, col):
        super().__init__(f"[Lexer Error] Line {line}, Col {col}: {msg}")
        self.line = line
        self.col = col


# Token patterns - ORDER MATTERS: longer/more-specific patterns first
_TOKEN_PATTERNS = [
    ('COMMENT',   r'//[^\n]*'),
    ('COLOR_LIT', r'#[0-9A-Fa-f]{6}'),
    ('FLOAT',     r'\d+\.\d+'),
    ('INTEGER',   r'\d+'),
    ('ID',        r'[A-Za-z_][A-Za-z0-9_]*'),
    ('LEQ',       r'<='),
    ('GEQ',       r'>='),
    ('NEQ',       r'!='),
    ('EQ2',       r'=='),
    ('ASSIGN',    r'='),
    ('PLUS',      r'\+'),
    ('MINUS',     r'-'),
    ('STAR',      r'\*'),
    ('SLASH',     r'/'),
    ('LT',        r'<'),
    ('GT',        r'>'),
    ('LPAREN',    r'\('),
    ('RPAREN',    r'\)'),
    ('COMMA',     r','),
    ('NEWLINE',   r'\n'),
    ('SKIP',      r'[ \t\r]+'),
]

_MASTER = re.compile('|'.join(f'(?P<{n}>{p})' for n, p in _TOKEN_PATTERNS))


class Lexer:
    """
    Tokenises PixelScript source code using a single master regex.

    Lexical grammar (regular expressions):
      COLOR_LIT  : #[0-9A-Fa-f]{6}
      FLOAT      : [0-9]+ . [0-9]+
      INTEGER    : [0-9]+
      IDENTIFIER : [A-Za-z_][A-Za-z0-9_]*
      COMMENT    : // followed by any chars until end of line
    """

    def tokenize(self, source: str) -> List[Token]:
        tokens: List[Token] = []
        line = 1
        line_start = 0

        for mo in _MASTER.finditer(source):
            kind  = mo.lastgroup
            value = mo.group()
            col   = mo.start() - line_start + 1

            if kind in ('SKIP', 'COMMENT'):
                continue
            elif kind == 'NEWLINE':
                tokens.append(Token(TokenType.NEWLINE, '\n', line, col))
                line += 1
                line_start = mo.end()
            elif kind == 'COLOR_LIT':
                tokens.append(Token(TokenType.COLOR_LIT, value, line, col))
            elif kind == 'FLOAT':
                tokens.append(Token(TokenType.FLOAT, float(value), line, col))
            elif kind == 'INTEGER':
                tokens.append(Token(TokenType.INTEGER, int(value), line, col))
            elif kind == 'ID':
                ttype = KEYWORDS.get(value.lower(), TokenType.IDENTIFIER)
                tokens.append(Token(ttype, value, line, col))
            elif kind == 'LEQ':
                tokens.append(Token(TokenType.LTE, value, line, col))
            elif kind == 'GEQ':
                tokens.append(Token(TokenType.GTE, value, line, col))
            elif kind == 'NEQ':
                tokens.append(Token(TokenType.NEQ, value, line, col))
            elif kind == 'EQ2':
                tokens.append(Token(TokenType.EQ, value, line, col))
            elif kind == 'ASSIGN':
                tokens.append(Token(TokenType.ASSIGN, value, line, col))
            elif kind == 'PLUS':
                tokens.append(Token(TokenType.PLUS, value, line, col))
            elif kind == 'MINUS':
                tokens.append(Token(TokenType.MINUS, value, line, col))
            elif kind == 'STAR':
                tokens.append(Token(TokenType.STAR, value, line, col))
            elif kind == 'SLASH':
                tokens.append(Token(TokenType.SLASH, value, line, col))
            elif kind == 'LT':
                tokens.append(Token(TokenType.LT, value, line, col))
            elif kind == 'GT':
                tokens.append(Token(TokenType.GT, value, line, col))
            elif kind == 'LPAREN':
                tokens.append(Token(TokenType.LPAREN, value, line, col))
            elif kind == 'RPAREN':
                tokens.append(Token(TokenType.RPAREN, value, line, col))
            elif kind == 'COMMA':
                tokens.append(Token(TokenType.COMMA, value, line, col))

        # Check for any unmatched characters
        matched_positions = set()
        for mo in _MASTER.finditer(source):
            for i in range(mo.start(), mo.end()):
                matched_positions.add(i)

        for i, ch in enumerate(source):
            if i not in matched_positions and ch != '\n':
                ln = source[:i].count('\n') + 1
                cl = i - source[:i].rfind('\n')
                raise LexerError(f"Unknown character {ch!r}", ln, cl)

        tokens.append(Token(TokenType.EOF, None, line, 0))
        return tokens
