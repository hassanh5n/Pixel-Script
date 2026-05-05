"""
PixelScript AST Node Definitions
CS4031 Compiler Construction - Spring 2026
"""

from dataclasses import dataclass, field
from typing import List, Optional, Any


# ─────────────────────────────────────────
#  Base
# ─────────────────────────────────────────
class ASTNode:
    pass


# ─────────────────────────────────────────
#  Expressions
# ─────────────────────────────────────────
@dataclass
class NumberLiteral(ASTNode):
    value: Any          # int or float
    line: int = 0

@dataclass
class ColorLiteral(ASTNode):
    value: str          # "#RRGGBB"
    line: int = 0

@dataclass
class Identifier(ASTNode):
    name: str
    line: int = 0

@dataclass
class BinaryOp(ASTNode):
    op: str
    left: ASTNode
    right: ASTNode
    line: int = 0

@dataclass
class UnaryOp(ASTNode):
    op: str
    operand: ASTNode
    line: int = 0

@dataclass
class FunctionCall(ASTNode):
    name: str
    args: List[ASTNode]
    line: int = 0


# ─────────────────────────────────────────
#  Statements
# ─────────────────────────────────────────
@dataclass
class CanvasDecl(ASTNode):
    width: ASTNode
    height: ASTNode
    line: int = 0

@dataclass
class ColorDecl(ASTNode):
    name: str
    value: ASTNode      # ColorLiteral
    line: int = 0

@dataclass
class BrushDef(ASTNode):
    name: str
    params: List[str]
    body: List[ASTNode]
    line: int = 0

@dataclass
class PlotStmt(ASTNode):
    x: ASTNode
    y: ASTNode
    color: ASTNode
    line: int = 0

@dataclass
class LoopStmt(ASTNode):
    var: str
    start: ASTNode
    end: ASTNode
    step: Optional[ASTNode]
    body: List[ASTNode]
    line: int = 0

@dataclass
class IfStmt(ASTNode):
    condition: ASTNode
    then_body: List[ASTNode]
    else_body: List[ASTNode]
    line: int = 0

@dataclass
class ReturnStmt(ASTNode):
    value: Optional[ASTNode]
    line: int = 0

@dataclass
class MirrorH(ASTNode):
    body: List[ASTNode]
    line: int = 0

@dataclass
class MirrorV(ASTNode):
    body: List[ASTNode]
    line: int = 0

@dataclass
class Program(ASTNode):
    statements: List[ASTNode] = field(default_factory=list)
