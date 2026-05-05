"""
PixelScript Code Generator - Phase 6: Code Generation
CS4031 Compiler Construction - Spring 2026

Interprets the optimized TAC instructions to produce:
  - A .ppm (Portable Pixmap) image file
  - Optional ASCII grid debug view
"""

import struct
from typing import List, Dict, Tuple, Optional
from .ir_gen import TACInstruction


class CodeGenError(Exception):
    def __init__(self, msg):
        super().__init__(f"[CodeGen Error] {msg}")


# ─────────────────────────────────────────
#  Canvas
# ─────────────────────────────────────────
class Canvas:
    def __init__(self, width: int, height: int):
        self.width  = width
        self.height = height
        self.pixels: List[List[Tuple[int,int,int]]] = [
            [(0, 0, 0)] * width for _ in range(height)
        ]

    def plot(self, x: int, y: int, color: Tuple[int,int,int]):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y][x] = color

    def to_ppm(self) -> bytes:
        """Export as PPM P6 binary format."""
        header = f"P6\n{self.width} {self.height}\n255\n".encode()
        rows = []
        for row in self.pixels:
            for r, g, b in row:
                rows.append(struct.pack('BBB', r, g, b))
        return header + b''.join(rows)

    def to_ascii(self, max_size: int = 32) -> str:
        """Print a simple ASCII representation for debug."""
        lines = []
        scale_x = max(1, self.width  // max_size)
        scale_y = max(1, self.height // max_size)
        for y in range(0, self.height, scale_y):
            row = ""
            for x in range(0, self.width, scale_x):
                r, g, b = self.pixels[y][x]
                row += "█" if (r or g or b) else "·"
            lines.append(row)
        return "\n".join(lines)


# ─────────────────────────────────────────
#  Code Generator / Interpreter
# ─────────────────────────────────────────
def _parse_color(val: str) -> Tuple[int, int, int]:
    """Convert #RRGGBB string to (R, G, B) tuple."""
    v = str(val).strip('"').strip("'").lstrip('#')
    if len(v) != 6:
        raise CodeGenError(f"Invalid color value: {val!r}")
    r = int(v[0:2], 16)
    g = int(v[2:4], 16)
    b = int(v[4:6], 16)
    return (r, g, b)


class VirtualMachine:
    def __init__(self, instructions: List[TACInstruction]):
        self.instructions = instructions
        self.canvas: Optional[Canvas] = None
        self._env: Dict[str, object] = {}
        self._brushes: Dict[str, dict] = {}
        self._call_stack: List[dict] = []
        self._param_queue: List = []
        self._mirror_h = False
        self._mirror_v = False
        # Build label -> index map
        self._labels: Dict[str, int] = {}
        for i, ins in enumerate(instructions):
            if ins.op == 'LABEL':
                self._labels[ins.dest] = i
        # Build brush -> (start_index, param_list) map
        self._brush_starts: Dict[str, Tuple[int, str]] = {}
        for i, ins in enumerate(instructions):
            if ins.op == 'FUNC':
                self._brush_starts[ins.dest] = (i, ins.arg1)

    def run(self) -> Canvas:
        pc = 0
        while pc < len(self.instructions):
            ins = self.instructions[pc]
            pc = self._exec(ins, pc)
        if self.canvas is None:
            raise CodeGenError("No canvas declared in program.")
        return self.canvas

    def _exec(self, ins: TACInstruction, pc: int) -> int:
        """Execute one TAC instruction, return next pc."""
        op = ins.op

        if op == 'CANVAS':
            w = int(self._resolve(ins.arg1))
            h = int(self._resolve(ins.arg2))
            self.canvas = Canvas(w, h)

        elif op == 'ASSIGN':
            self._env[ins.dest] = self._resolve(ins.arg1)

        elif op == 'BINOP':
            op_sym, rhs_name = ins.arg2
            lval = self._resolve(ins.arg1)
            rval = self._resolve(rhs_name)
            self._env[ins.dest] = self._eval_binop(op_sym, lval, rval)

        elif op == 'UNOP':
            self._env[ins.dest] = -self._resolve(ins.arg1)

        elif op == 'PLOT':
            x = int(self._resolve(ins.arg1))
            y = int(self._resolve(ins.arg2))
            color_val = self._resolve(ins.dest)
            color = _parse_color(str(color_val))
            if self.canvas:
                self.canvas.plot(x, y, color)
                if self._mirror_h:
                    self.canvas.plot(self.canvas.width - 1 - x, y, color)
                if self._mirror_v:
                    self.canvas.plot(x, self.canvas.height - 1 - y, color)

        elif op == 'LABEL':
            pass  # labels are no-ops at runtime

        elif op == 'GOTO':
            target = self._labels.get(ins.dest)
            if target is None:
                raise CodeGenError(f"Undefined label {ins.dest}")
            return target + 1

        elif op == 'IF_FALSE':
            cond = self._resolve(ins.arg1)
            if not cond:
                target = self._labels.get(ins.dest)
                if target is None:
                    raise CodeGenError(f"Undefined label {ins.dest}")
                return target + 1

        elif op == 'PARAM':
            self._param_queue.append(self._resolve(ins.arg1))

        elif op == 'CALL':
            brush_name = ins.dest
            n_args = ins.arg1
            args = self._param_queue[-n_args:]
            self._param_queue = self._param_queue[:-n_args]
            self._call_brush(brush_name, args, pc)
            return pc + 1   # return address handled by RETURN

        elif op == 'FUNC':
            # Skip over brush body until ENDFUNC (don't execute at definition time)
            depth = 1
            pc += 1
            while pc < len(self.instructions):
                if self.instructions[pc].op == 'FUNC':
                    depth += 1
                elif self.instructions[pc].op == 'ENDFUNC':
                    depth -= 1
                    if depth == 0:
                        return pc + 1
                pc += 1
            return pc

        elif op == 'ENDFUNC':
            # Pop call stack and return to caller
            if self._call_stack:
                frame = self._call_stack.pop()
                self._env = frame['env']
                return frame['return_pc']
            return pc + 1

        elif op == 'RETURN':
            if self._call_stack:
                frame = self._call_stack.pop()
                self._env = frame['env']
                return frame['return_pc']
            return pc + 1

        elif op == 'MIRROR_H_START':
            self._mirror_h = True

        elif op == 'MIRROR_H_END':
            self._mirror_h = False

        elif op == 'MIRROR_V_START':
            self._mirror_v = True

        elif op == 'MIRROR_V_END':
            self._mirror_v = False

        return pc + 1

    def _call_brush(self, name: str, args: List, return_pc: int):
        if name not in self._brush_starts:
            raise CodeGenError(f"Undefined brush '{name}'")
        start_pc, param_str = self._brush_starts[name]
        params = [p.strip() for p in param_str.split(',') if p.strip()]
        # Save current env and push call frame
        saved_env = dict(self._env)
        self._call_stack.append({
            'env': saved_env,
            'return_pc': return_pc + 1
        })
        # Bind PARAM_<name> values so the first ASSIGN in brush can resolve them
        for param, arg_val in zip(params, args):
            self._env[f'PARAM_{param}'] = arg_val
        # Execute brush body (skip the FUNC instruction itself)
        pc = start_pc + 1
        while pc < len(self.instructions):
            ins = self.instructions[pc]
            if ins.op == 'ENDFUNC' or ins.op == 'RETURN':
                if self._call_stack:
                    frame = self._call_stack.pop()
                    self._env = frame['env']
                return
            pc = self._exec(ins, pc)

    def _resolve(self, val):
        if val is None:
            return 0
        if isinstance(val, (int, float)):
            return val
        s = str(val)
        if s in self._env:
            return self._env[s]
        # Numeric literal as string
        try:
            return int(s)
        except ValueError:
            pass
        try:
            return float(s)
        except ValueError:
            pass
        return val  # return as-is (e.g. color string)

    def _eval_binop(self, op: str, a, b):
        try:
            fa, fb = float(a), float(b)
        except (TypeError, ValueError):
            return 0
        if op == '+':  return fa + fb
        if op == '-':  return fa - fb
        if op == '*':  return fa * fb
        if op == '/':  return fa / fb if fb != 0 else 0
        if op == '==': return int(fa == fb)
        if op == '!=': return int(fa != fb)
        if op == '<':  return int(fa < fb)
        if op == '>':  return int(fa > fb)
        if op == '<=': return int(fa <= fb)
        if op == '>=': return int(fa >= fb)
        return 0
