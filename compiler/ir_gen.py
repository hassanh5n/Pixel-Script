"""
PixelScript IR Generator - Phase 4: Intermediate Code (Three-Address Code)
CS4031 Compiler Construction - Spring 2026

TAC Instructions:
  t0 = op t1, t2     (binary)
  t0 = op t1         (unary)
  t0 = <literal>     (assignment)
  PLOT t_x, t_y, t_c (plot pixel)
  LABEL L0:          (branch target)
  IF t GOTO L0       (conditional jump)
  GOTO L0            (unconditional jump)
  PARAM t0           (push argument)
  CALL brush_name, N (call brush with N args)
  CANVAS W, H        (set canvas size)
  MIRROR_H_START / MIRROR_H_END
  MIRROR_V_START / MIRROR_V_END
  FUNC brush_name    (brush definition start)
  ENDFUNC            (brush definition end)
  RETURN t0          (return from brush)
"""

from typing import List, Optional, Dict
from .ast_nodes import *


class TACInstruction:
    def __init__(self, op: str, dest=None, arg1=None, arg2=None):
        self.op   = op
        self.dest = dest
        self.arg1 = arg1
        self.arg2 = arg2

    def __str__(self):
        if self.op == 'ASSIGN':
            return f"    {self.dest} = {self.arg1}"
        elif self.op == 'BINOP':
            return f"    {self.dest} = {self.arg1} {self.arg2[0]} {self.arg2[1]}"
        elif self.op == 'UNOP':
            return f"    {self.dest} = -{self.arg1}"
        elif self.op == 'PLOT':
            return f"    PLOT({self.arg1}, {self.arg2}, {self.dest})"
        elif self.op == 'LABEL':
            return f"{self.dest}:"
        elif self.op == 'GOTO':
            return f"    GOTO {self.dest}"
        elif self.op == 'IF_FALSE':
            return f"    IF_FALSE {self.arg1} GOTO {self.dest}"
        elif self.op == 'PARAM':
            return f"    PARAM {self.arg1}"
        elif self.op == 'CALL':
            return f"    CALL {self.dest}, {self.arg1}"
        elif self.op == 'CANVAS':
            return f"    CANVAS {self.arg1}, {self.arg2}"
        elif self.op == 'FUNC':
            return f"\nFUNC {self.dest}({self.arg1}):"
        elif self.op == 'ENDFUNC':
            return f"    ENDFUNC"
        elif self.op == 'RETURN':
            return f"    RETURN {self.arg1 or ''}"
        elif self.op in ('MIRROR_H_START', 'MIRROR_H_END', 'MIRROR_V_START', 'MIRROR_V_END'):
            return f"    {self.op}"
        else:
            return f"    {self.op} {self.dest or ''} {self.arg1 or ''} {self.arg2 or ''}"


class IRGenerator:
    def __init__(self):
        self.instructions: List[TACInstruction] = []
        self._temp_count = 0
        self._label_count = 0
        self._env: Dict[str, str] = {}   # name -> temp
        self._scope_stack: List[Dict] = [{}]

    def _new_temp(self) -> str:
        self._temp_count += 1
        return f"t{self._temp_count}"

    def _new_label(self) -> str:
        self._label_count += 1
        return f"L{self._label_count}"

    def _emit(self, *args, **kwargs):
        self.instructions.append(TACInstruction(*args, **kwargs))

    def _set_var(self, name: str, temp: str):
        self._scope_stack[-1][name] = temp

    def _get_var(self, name: str) -> Optional[str]:
        for scope in reversed(self._scope_stack):
            if name in scope:
                return scope[name]
        return name   # treat as constant name (colors etc.)

    def _push_scope(self):
        self._scope_stack.append({})

    def _pop_scope(self):
        self._scope_stack.pop()

    # ── Entry ─────────────────────────────────────────────────────
    def generate(self, program: Program) -> List[TACInstruction]:
        for stmt in program.statements:
            self._gen(stmt)
        return self.instructions

    def dump(self) -> str:
        return "\n".join(str(i) for i in self.instructions)

    # ── Dispatcher ────────────────────────────────────────────────
    def _gen(self, node: ASTNode) -> Optional[str]:
        method = f"_gen_{type(node).__name__}"
        visitor = getattr(self, method, lambda n: None)
        return visitor(node)

    # ── Statement generators ──────────────────────────────────────
    def _gen_CanvasDecl(self, node: CanvasDecl):
        w = self._gen(node.width)
        h = self._gen(node.height)
        self._emit('CANVAS', arg1=w, arg2=h)

    def _gen_ColorDecl(self, node: ColorDecl):
        t = self._new_temp()
        self._emit('ASSIGN', dest=t, arg1=node.value.value)
        self._set_var(node.name, t)

    def _gen_BrushDef(self, node: BrushDef):
        self._emit('FUNC', dest=node.name, arg1=', '.join(node.params))
        self._push_scope()
        # Declare params as temps
        for p in node.params:
            t = self._new_temp()
            self._emit('ASSIGN', dest=t, arg1=f'PARAM_{p}')
            self._set_var(p, t)
        for stmt in node.body:
            self._gen(stmt)
        self._pop_scope()
        self._emit('ENDFUNC')

    def _gen_PlotStmt(self, node: PlotStmt):
        tx = self._gen(node.x)
        ty = self._gen(node.y)
        tc = self._gen(node.color)
        self._emit('PLOT', dest=tc, arg1=tx, arg2=ty)

    def _gen_LoopStmt(self, node: LoopStmt):
        self._push_scope()
        t_var   = self._new_temp()
        t_start = self._gen(node.start)
        t_end   = self._gen(node.end)
        t_step  = self._gen(node.step) if node.step else '1'
        self._emit('ASSIGN', dest=t_var, arg1=t_start)
        self._set_var(node.var, t_var)

        L_start = self._new_label()
        L_end   = self._new_label()
        self._emit('LABEL', dest=L_start)

        # Condition: if var > end goto L_end
        t_cond = self._new_temp()
        self._emit('BINOP', dest=t_cond, arg1=t_var, arg2=('<=', t_end))
        self._emit('IF_FALSE', dest=L_end, arg1=t_cond)

        for stmt in node.body:
            self._gen(stmt)

        # Increment
        t_next = self._new_temp()
        self._emit('BINOP', dest=t_next, arg1=t_var, arg2=('+', t_step))
        self._emit('ASSIGN', dest=t_var, arg1=t_next)
        self._emit('GOTO', dest=L_start)
        self._emit('LABEL', dest=L_end)
        self._pop_scope()

    def _gen_IfStmt(self, node: IfStmt):
        t_cond = self._gen(node.condition)
        L_else  = self._new_label()
        L_end   = self._new_label()
        self._emit('IF_FALSE', dest=L_else, arg1=t_cond)
        self._push_scope()
        for s in node.then_body:
            self._gen(s)
        self._pop_scope()
        if node.else_body:
            self._emit('GOTO', dest=L_end)
        self._emit('LABEL', dest=L_else)
        if node.else_body:
            self._push_scope()
            for s in node.else_body:
                self._gen(s)
            self._pop_scope()
            self._emit('LABEL', dest=L_end)

    def _gen_FunctionCall(self, node: FunctionCall) -> str:
        arg_temps = [self._gen(a) for a in node.args]
        for t in arg_temps:
            self._emit('PARAM', arg1=t)
        t_ret = self._new_temp()
        self._emit('CALL', dest=node.name, arg1=len(node.args))
        return t_ret

    def _gen_MirrorH(self, node: MirrorH):
        self._emit('MIRROR_H_START')
        self._push_scope()
        for s in node.body:
            self._gen(s)
        self._pop_scope()
        self._emit('MIRROR_H_END')

    def _gen_MirrorV(self, node: MirrorV):
        self._emit('MIRROR_V_START')
        self._push_scope()
        for s in node.body:
            self._gen(s)
        self._pop_scope()
        self._emit('MIRROR_V_END')

    def _gen_ReturnStmt(self, node: ReturnStmt):
        t = self._gen(node.value) if node.value else None
        self._emit('RETURN', arg1=t)

    # ── Expression generators ─────────────────────────────────────
    def _gen_NumberLiteral(self, node: NumberLiteral) -> str:
        t = self._new_temp()
        self._emit('ASSIGN', dest=t, arg1=node.value)
        return t

    def _gen_ColorLiteral(self, node: ColorLiteral) -> str:
        t = self._new_temp()
        self._emit('ASSIGN', dest=t, arg1=f'"{node.value}"')
        return t

    def _gen_Identifier(self, node: Identifier) -> str:
        return self._get_var(node.name)

    def _gen_BinaryOp(self, node: BinaryOp) -> str:
        tl = self._gen(node.left)
        tr = self._gen(node.right)
        t  = self._new_temp()
        self._emit('BINOP', dest=t, arg1=tl, arg2=(node.op, tr))
        return t

    def _gen_UnaryOp(self, node: UnaryOp) -> str:
        to = self._gen(node.operand)
        t  = self._new_temp()
        self._emit('UNOP', dest=t, arg1=to)
        return t
