"""
PixelScript Semantic Analyzer - Phase 3: Semantic Analysis
CS4031 Compiler Construction - Spring 2026

Responsibilities:
  - Symbol table construction and scope management
  - Type checking (colors, numbers, identifiers)
  - Bounds checking for canvas references
  - Brush call arity validation
"""

from typing import Dict, List, Optional, Any
from .ast_nodes import *


class SemanticError(Exception):
    def __init__(self, msg, line=0):
        super().__init__(f"[Semantic Error] Line {line}: {msg}")
        self.line = line


# ─────────────────────────────────────────
#  Symbol Table
# ─────────────────────────────────────────
class SymbolEntry:
    def __init__(self, name: str, kind: str, type_: str, value=None, params=None):
        self.name   = name
        self.kind   = kind      # 'color', 'variable', 'brush', 'param'
        self.type_  = type_     # 'int', 'float', 'color', 'brush'
        self.value  = value
        self.params = params or []

    def __repr__(self):
        return f"<{self.kind} {self.name}: {self.type_}>"


class SymbolTable:
    """Scoped symbol table implemented as a stack of dicts."""

    def __init__(self):
        self._scopes: List[Dict[str, SymbolEntry]] = [{}]  # global scope

    def push_scope(self):
        self._scopes.append({})

    def pop_scope(self):
        if len(self._scopes) > 1:
            self._scopes.pop()

    def define(self, entry: SymbolEntry):
        self._scopes[-1][entry.name] = entry

    def lookup(self, name: str) -> Optional[SymbolEntry]:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def dump(self) -> str:
        lines = []
        for depth, scope in enumerate(self._scopes):
            lines.append(f"  Scope {depth}:")
            for name, entry in scope.items():
                lines.append(f"    {name:15s} kind={entry.kind:10s} type={entry.type_}")
        return "\n".join(lines)

    @property
    def current_depth(self):
        return len(self._scopes) - 1


# ─────────────────────────────────────────
#  Semantic Analyzer
# ─────────────────────────────────────────
class SemanticAnalyzer:
    def __init__(self):
        self.table = SymbolTable()
        self.canvas_w: Optional[int] = None
        self.canvas_h: Optional[int] = None
        self._in_brush = False
        self.errors: List[SemanticError] = []

    def _error(self, msg, line=0):
        err = SemanticError(msg, line)
        self.errors.append(err)
        print(str(err))

    def analyze(self, program: Program):
        for stmt in program.statements:
            self._visit(stmt)
        if self.errors:
            raise SemanticError(f"{len(self.errors)} semantic error(s) found.")

    def _visit(self, node: ASTNode):
        method = f"_visit_{type(node).__name__}"
        visitor = getattr(self, method, self._generic_visit)
        return visitor(node)

    def _generic_visit(self, node):
        return 'any'

    # ── Visitors ──────────────────────────────────────────────────
    def _visit_Program(self, node: Program):
        for s in node.statements:
            self._visit(s)

    def _visit_CanvasDecl(self, node: CanvasDecl):
        w = self._eval_const(node.width)
        h = self._eval_const(node.height)
        if w is not None:
            if not (1 <= w <= 256):
                self._error(f"Canvas width {w} out of range [1,256]", node.line)
            self.canvas_w = w
        if h is not None:
            if not (1 <= h <= 256):
                self._error(f"Canvas height {h} out of range [1,256]", node.line)
            self.canvas_h = h
        # Register canvas symbol
        self.table.define(SymbolEntry('__canvas_w__', 'variable', 'int', w))
        self.table.define(SymbolEntry('__canvas_h__', 'variable', 'int', h))

    def _visit_ColorDecl(self, node: ColorDecl):
        if self.table.lookup(node.name):
            self._error(f"Re-definition of '{node.name}'", node.line)
        self.table.define(SymbolEntry(node.name, 'color', 'color', node.value.value))

    def _visit_BrushDef(self, node: BrushDef):
        if self.table.lookup(node.name):
            self._error(f"Re-definition of brush '{node.name}'", node.line)
        self.table.define(SymbolEntry(node.name, 'brush', 'brush', params=node.params))
        # Validate body inside brush scope
        self.table.push_scope()
        self._in_brush = True
        for p in node.params:
            self.table.define(SymbolEntry(p, 'param', 'int'))
        for s in node.body:
            self._visit(s)
        self._in_brush = False
        self.table.pop_scope()

    def _visit_PlotStmt(self, node: PlotStmt):
        self._visit(node.x)
        self._visit(node.y)
        color_type = self._visit(node.color)
        if color_type not in ('color', 'any'):
            self._error("Third argument to plot() must be a color", node.line)

    def _visit_LoopStmt(self, node: LoopStmt):
        self.table.push_scope()
        self.table.define(SymbolEntry(node.var, 'variable', 'int'))
        self._visit(node.start)
        self._visit(node.end)
        if node.step:
            self._visit(node.step)
        for s in node.body:
            self._visit(s)
        self.table.pop_scope()

    def _visit_IfStmt(self, node: IfStmt):
        self._visit(node.condition)
        self.table.push_scope()
        for s in node.then_body:
            self._visit(s)
        self.table.pop_scope()
        if node.else_body:
            self.table.push_scope()
            for s in node.else_body:
                self._visit(s)
            self.table.pop_scope()

    def _visit_FunctionCall(self, node: FunctionCall):
        entry = self.table.lookup(node.name)
        if entry is None:
            self._error(f"Undefined brush/function '{node.name}'", node.line)
            return 'any'
        if entry.kind != 'brush':
            self._error(f"'{node.name}' is not a brush", node.line)
            return 'any'
        if len(node.args) != len(entry.params):
            self._error(
                f"Brush '{node.name}' expects {len(entry.params)} args, got {len(node.args)}",
                node.line
            )
        for a in node.args:
            self._visit(a)
        return 'any'

    def _visit_MirrorH(self, node: MirrorH):
        if self.canvas_w is None:
            self._error("mirror_h used before canvas declaration", node.line)
        self.table.push_scope()
        for s in node.body:
            self._visit(s)
        self.table.pop_scope()

    def _visit_MirrorV(self, node: MirrorV):
        if self.canvas_h is None:
            self._error("mirror_v used before canvas declaration", node.line)
        self.table.push_scope()
        for s in node.body:
            self._visit(s)
        self.table.pop_scope()

    def _visit_ReturnStmt(self, node: ReturnStmt):
        if not self._in_brush:
            self._error("'return' outside brush definition", node.line)
        if node.value:
            self._visit(node.value)

    def _visit_NumberLiteral(self, node: NumberLiteral):
        return 'float' if isinstance(node.value, float) else 'int'

    def _visit_ColorLiteral(self, node: ColorLiteral):
        return 'color'

    def _visit_Identifier(self, node: Identifier):
        entry = self.table.lookup(node.name)
        if entry is None:
            self._error(f"Undefined identifier '{node.name}'", node.line)
            return 'any'
        return entry.type_

    def _visit_BinaryOp(self, node: BinaryOp):
        lt = self._visit(node.left)
        rt = self._visit(node.right)
        if lt == 'color' or rt == 'color':
            if node.op not in ('==', '!='):
                self._error("Cannot perform arithmetic on color types", node.line)
        return 'int' if lt == 'int' and rt == 'int' else 'float'

    def _visit_UnaryOp(self, node: UnaryOp):
        return self._visit(node.operand)

    # ── Const Eval ────────────────────────────────────────────────
    def _eval_const(self, node: ASTNode) -> Optional[int]:
        if isinstance(node, NumberLiteral):
            return int(node.value)
        return None
