"""
PixelScript Optimizer - Phase 5: Basic Optimization
CS4031 Compiler Construction - Spring 2026

Optimizations implemented:
  1. Constant Folding  - evaluate constant arithmetic at compile time
  2. Dead Code Elimination - remove instructions after GOTO/RETURN with no label
  3. Peephole Optimization - remove redundant assignments (t1 = t2; t2 = t1)
"""

from typing import List, Dict, Optional
from .ir_gen import TACInstruction


class Optimizer:
    def __init__(self, instructions: List[TACInstruction]):
        self.instructions = instructions
        self.stats = {'folded': 0, 'dead_removed': 0, 'peephole': 0}

    def optimize(self) -> List[TACInstruction]:
        code = list(self.instructions)
        code = self._constant_folding(code)
        code = self._dead_code_elimination(code)
        code = self._peephole(code)
        return code

    # ── 1. Constant Folding ───────────────────────────────────────
    def _constant_folding(self, code: List[TACInstruction]) -> List[TACInstruction]:
        """
        If a BINOP has two literal operands, compute the result at compile time.
        Track temp values that are known constants (constant propagation).
        """
        const_map: Dict[str, object] = {}
        result = []

        for instr in code:
            if instr.op == 'ASSIGN' and _is_literal(instr.arg1):
                const_map[instr.dest] = _to_num(instr.arg1)
                result.append(instr)
            elif instr.op == 'BINOP':
                op, rhs = instr.arg2
                lhs = instr.arg1
                # Resolve temps to constants
                lval = const_map.get(lhs, lhs) if isinstance(lhs, str) else lhs
                rval = const_map.get(rhs, rhs) if isinstance(rhs, str) else rhs
                if _is_literal(lval) and _is_literal(rval):
                    try:
                        res = _eval_op(op, _to_num(lval), _to_num(rval))
                        new_instr = TACInstruction('ASSIGN', dest=instr.dest, arg1=res)
                        const_map[instr.dest] = res
                        result.append(new_instr)
                        self.stats['folded'] += 1
                        continue
                    except Exception:
                        pass
                result.append(instr)
            elif instr.op == 'UNOP':
                val = const_map.get(instr.arg1, instr.arg1)
                if _is_literal(val):
                    res = -_to_num(val)
                    new_instr = TACInstruction('ASSIGN', dest=instr.dest, arg1=res)
                    const_map[instr.dest] = res
                    result.append(new_instr)
                    self.stats['folded'] += 1
                else:
                    result.append(instr)
            else:
                result.append(instr)

        return result

    # ── 2. Dead Code Elimination ──────────────────────────────────
    def _dead_code_elimination(self, code: List[TACInstruction]) -> List[TACInstruction]:
        """
        Remove instructions that follow an unconditional GOTO or RETURN
        and have no label, since they can never be executed.
        """
        result = []
        dead = False
        for instr in code:
            if instr.op == 'LABEL':
                dead = False
            if not dead:
                result.append(instr)
            elif instr.op == 'LABEL':
                result.append(instr)
            else:
                self.stats['dead_removed'] += 1

            if instr.op in ('GOTO', 'RETURN'):
                dead = True
        return result

    # ── 3. Peephole Optimization ──────────────────────────────────
    def _peephole(self, code: List[TACInstruction]) -> List[TACInstruction]:
        """
        Remove adjacent redundant copies:
          t1 = t2
          t2 = t1    <- redundant if t2 not changed between
        Also remove self-assignments: t1 = t1
        """
        result = list(code)
        changed = True
        while changed:
            changed = False
            i = 0
            new_result = []
            while i < len(result):
                instr = result[i]
                # Remove self-assignment: t1 = t1
                if instr.op == 'ASSIGN' and instr.dest == instr.arg1:
                    self.stats['peephole'] += 1
                    changed = True
                    i += 1
                    continue
                # Remove redundant copy pair: t1=t2 followed by t2=t1
                if (i + 1 < len(result)
                        and instr.op == 'ASSIGN'
                        and result[i+1].op == 'ASSIGN'
                        and instr.dest == result[i+1].arg1
                        and instr.arg1 == result[i+1].dest):
                    # Keep first, drop second
                    new_result.append(instr)
                    self.stats['peephole'] += 1
                    changed = True
                    i += 2
                    continue
                new_result.append(instr)
                i += 1
            result = new_result
        return result

    def report(self) -> str:
        return (f"Optimization report: "
                f"{self.stats['folded']} constants folded, "
                f"{self.stats['dead_removed']} dead instructions removed, "
                f"{self.stats['peephole']} peephole passes applied.")


# ── Helpers ───────────────────────────────────────────────────────
def _is_literal(val) -> bool:
    if isinstance(val, (int, float)):
        return True
    if isinstance(val, str):
        try:
            float(val)
            return True
        except (ValueError, TypeError):
            return False
    return False


def _to_num(val):
    if isinstance(val, (int, float)):
        return val
    return float(val) if '.' in str(val) else int(val)


def _eval_op(op: str, a, b):
    if op == '+':   return a + b
    if op == '-':   return a - b
    if op == '*':   return a * b
    if op == '/':
        if b == 0:
            raise ZeroDivisionError("Division by zero in constant folding")
        return a / b
    if op == '==':  return int(a == b)
    if op == '!=':  return int(a != b)
    if op == '<':   return int(a < b)
    if op == '>':   return int(a > b)
    if op == '<=':  return int(a <= b)
    if op == '>=':  return int(a >= b)
    raise ValueError(f"Unknown op {op}")
