#!/usr/bin/env python3
"""
PixelScript Compiler - Main Entry Point
CS4031 Compiler Construction - Spring 2026
Team: Aaqib Al Amin (23k-0625), Suhaib Raza (23k-0621), Hassan Nafees (23K-0769)

Usage:
  python compiler.py input.pxs -o output.ppm
  python compiler.py input.pxs --debug
  python compiler.py --interactive
"""

import sys
import os
import argparse

# Allow running from the project root
sys.path.insert(0, os.path.dirname(__file__))

from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParseError
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir_gen import IRGenerator
from compiler.optimizer import Optimizer
from compiler.codegen import VirtualMachine, CodeGenError


# ─────────────────────────────────────────
#  Pipeline
# ─────────────────────────────────────────
def compile_source(source: str, debug: bool = False) -> bytes:
    """
    Full compilation pipeline.
    Returns raw PPM bytes on success, raises on error.
    """
    # ── Phase 1: Lexical Analysis ──────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 1: LEXICAL ANALYSIS")
        print("══════════════════════════════════════")
    lexer  = Lexer()
    tokens = lexer.tokenize(source)
    if debug:
        for tok in tokens:
            print(f"  {tok}")

    # ── Phase 2: Syntax Analysis ───────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 2: SYNTAX ANALYSIS (AST)")
        print("══════════════════════════════════════")
    parser = Parser(tokens)
    ast    = parser.parse()
    if debug:
        _print_ast(ast, indent=2)

    # ── Phase 3: Semantic Analysis ─────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 3: SEMANTIC ANALYSIS")
        print("══════════════════════════════════════")
    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    if debug:
        print("Symbol Table:")
        print(analyzer.table.dump())

    # ── Phase 4: IR Generation ─────────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 4: THREE-ADDRESS CODE (TAC)")
        print("══════════════════════════════════════")
    ir_gen = IRGenerator()
    tac    = ir_gen.generate(ast)
    if debug:
        print(ir_gen.dump())

    # ── Phase 5: Optimization ──────────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 5: OPTIMIZATION")
        print("══════════════════════════════════════")
    opt      = Optimizer(tac)
    opt_tac  = opt.optimize()
    if debug:
        print("Optimized TAC:")
        opt_ir = IRGenerator()
        # Print optimized instructions directly
        for ins in opt_tac:
            print(str(ins))
        print("\n" + opt.report())

    # ── Phase 6: Code Generation ───────────────────────────────
    if debug:
        print("\n══════════════════════════════════════")
        print(" PHASE 6: CODE GENERATION")
        print("══════════════════════════════════════")
    vm     = VirtualMachine(opt_tac)
    canvas = vm.run()
    if debug:
        print(f"Canvas: {canvas.width}x{canvas.height}")
        print("ASCII preview:")
        print(canvas.to_ascii())

    return canvas.to_ppm()


# ─────────────────────────────────────────
#  REPL
# ─────────────────────────────────────────
def repl():
    print("PixelScript REPL - type 'exit' to quit, 'run' to compile current buffer")
    print("──────────────────────────────────────────────────────────────────────")
    lines = []
    while True:
        try:
            line = input("pxs> ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if line.strip().lower() == 'exit':
            break
        elif line.strip().lower() == 'run':
            source = "\n".join(lines)
            try:
                ppm = compile_source(source, debug=True)
                out = "repl_output.ppm"
                with open(out, 'wb') as f:
                    f.write(ppm)
                print(f"Output written to {out}")
            except Exception as e:
                print(str(e))
            lines = []
        elif line.strip().lower() == 'clear':
            lines = []
            print("Buffer cleared.")
        else:
            lines.append(line)


# ─────────────────────────────────────────
#  Debug AST Printer
# ─────────────────────────────────────────
def _print_ast(node, indent=0):
    prefix = ' ' * indent
    name = type(node).__name__
    from compiler.ast_nodes import (Program, CanvasDecl, ColorDecl, BrushDef,
                                     PlotStmt, LoopStmt, IfStmt, FunctionCall,
                                     MirrorH, MirrorV, ReturnStmt,
                                     NumberLiteral, ColorLiteral, Identifier,
                                     BinaryOp, UnaryOp)
    if isinstance(node, Program):
        print(f"{prefix}Program:")
        for s in node.statements:
            _print_ast(s, indent + 2)
    elif isinstance(node, CanvasDecl):
        print(f"{prefix}CanvasDecl:")
        _print_ast(node.width,  indent + 2)
        _print_ast(node.height, indent + 2)
    elif isinstance(node, ColorDecl):
        print(f"{prefix}ColorDecl: {node.name}")
        _print_ast(node.value, indent + 2)
    elif isinstance(node, BrushDef):
        print(f"{prefix}BrushDef: {node.name}({', '.join(node.params)})")
        for s in node.body:
            _print_ast(s, indent + 2)
    elif isinstance(node, PlotStmt):
        print(f"{prefix}PlotStmt:")
        _print_ast(node.x,     indent + 2)
        _print_ast(node.y,     indent + 2)
        _print_ast(node.color, indent + 2)
    elif isinstance(node, LoopStmt):
        print(f"{prefix}LoopStmt: {node.var}")
        _print_ast(node.start, indent + 2)
        _print_ast(node.end,   indent + 2)
        if node.step:
            _print_ast(node.step, indent + 2)
        for s in node.body:
            _print_ast(s, indent + 2)
    elif isinstance(node, IfStmt):
        print(f"{prefix}IfStmt:")
        _print_ast(node.condition, indent + 2)
        print(f"{prefix}  Then:")
        for s in node.then_body:
            _print_ast(s, indent + 4)
        if node.else_body:
            print(f"{prefix}  Else:")
            for s in node.else_body:
                _print_ast(s, indent + 4)
    elif isinstance(node, FunctionCall):
        print(f"{prefix}FunctionCall: {node.name}()")
        for a in node.args:
            _print_ast(a, indent + 2)
    elif isinstance(node, (MirrorH, MirrorV)):
        print(f"{prefix}{name}:")
        for s in node.body:
            _print_ast(s, indent + 2)
    elif isinstance(node, ReturnStmt):
        print(f"{prefix}ReturnStmt:")
        if node.value:
            _print_ast(node.value, indent + 2)
    elif isinstance(node, NumberLiteral):
        print(f"{prefix}Number: {node.value}")
    elif isinstance(node, ColorLiteral):
        print(f"{prefix}Color: {node.value}")
    elif isinstance(node, Identifier):
        print(f"{prefix}Identifier: {node.name}")
    elif isinstance(node, BinaryOp):
        print(f"{prefix}BinaryOp: {node.op}")
        _print_ast(node.left,  indent + 2)
        _print_ast(node.right, indent + 2)
    elif isinstance(node, UnaryOp):
        print(f"{prefix}UnaryOp: {node.op}")
        _print_ast(node.operand, indent + 2)
    else:
        print(f"{prefix}{name}")


# ─────────────────────────────────────────
#  Main
# ─────────────────────────────────────────
def main():
    p = argparse.ArgumentParser(
        description='PixelScript Compiler - CS4031 Spring 2026'
    )
    p.add_argument('input', nargs='?', help='Source file (.pxs)')
    p.add_argument('-o', '--output', default='output.ppm',
                   help='Output file (default: output.ppm)')
    p.add_argument('--debug', action='store_true',
                   help='Show all compiler phases and intermediate representations')
    p.add_argument('--interactive', action='store_true',
                   help='Launch interactive REPL mode')
    args = p.parse_args()

    if args.interactive:
        repl()
        return

    if not args.input:
        p.print_help()
        sys.exit(1)

    try:
        with open(args.input, 'r') as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Error: File '{args.input}' not found.")
        sys.exit(1)

    try:
        ppm_bytes = compile_source(source, debug=args.debug)
        with open(args.output, 'wb') as f:
            f.write(ppm_bytes)
        print(f"✓ Compiled '{args.input}' → '{args.output}'")
    except (LexerError, ParseError, SemanticError, CodeGenError) as e:
        print(str(e))
        sys.exit(1)
    except Exception as e:
        print(f"[Internal Error] {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
