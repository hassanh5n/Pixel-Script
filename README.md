# PixelScript Compiler
**CS4031 – Compiler Construction | Spring 2026**

| | |
|---|---|
| **Team** | Aaqib Al Amin (23k-0625), Suhaib Raza (23k-0621), Hassan Nafees (23K-0769) |
| **Theme** | Pixel Art Generator DSL |
| **Target** | PPM image files (Portable Pixmap) |
| **Language** | Python 3.8+ |

---

## Setup

```bash
# No external dependencies required — uses Python standard library only
python --version   # requires 3.8+
```

---

## Usage

```bash
# Compile a .pxs source file to a .ppm image
python compiler.py input.pxs -o output.ppm

# Show all 6 compiler phases and intermediate representations
python compiler.py input.pxs --debug

# Launch interactive REPL mode
python compiler.py --interactive
```

---

## Project Structure

```
pixelscript/
├── compiler.py              # CLI entry point (all phases wired together)
├── compiler/
│   ├── lexer.py             # Phase 1: Lexical Analysis (tokeniser)
│   ├── ast_nodes.py         # AST node dataclasses
│   ├── parser.py            # Phase 2: Syntax Analysis (recursive descent)
│   ├── semantic.py          # Phase 3: Semantic Analysis + Symbol Table
│   ├── ir_gen.py            # Phase 4: Three-Address Code generation
│   ├── optimizer.py         # Phase 5: Constant folding, DCE, peephole
│   └── codegen.py           # Phase 6: Virtual Machine + PPM output
└── tests/
    ├── test1_heart.pxs      # Heart sprite using brush + loop
    ├── test2_stars.pxs      # Star pattern using brush + loop with step
    ├── test3_checker.pxs    # Checkerboard using brush + nested conditions
    ├── test4_mirror.pxs     # Symmetric sprite using mirror_h
    └── test5_error.pxs      # Error handling test (undefined brush)
```

---

## Compiler Phases

| Phase | File | Description |
|---|---|---|
| 1. Lexical Analysis | `lexer.py` | Regex-based tokeniser, 35 token types |
| 2. Syntax Analysis | `parser.py` | Recursive descent parser, full EBNF grammar |
| 3. Semantic Analysis | `semantic.py` | Scoped symbol table, type checking, arity validation |
| 4. IR Generation | `ir_gen.py` | Three-Address Code (TAC) with temps and labels |
| 5. Optimisation | `optimizer.py` | Constant folding, dead code elimination, peephole |
| 6. Code Generation | `codegen.py` | Stack-based VM, produces binary PPM image |

---

## PixelScript Language Quick Reference

```pixelscript
// Set canvas size (max 256x256)
canvas 16, 16

// Define color constants
color RED = #FF0000

// Define reusable brush (function)
brush my_brush(x, y)
    plot(x, y, RED)
end

// Loop with optional step
loop i from 0 to 15 step 2
    my_brush(i, 8)
end

// Conditional
if i > 4 then
    plot(i, 0, RED)
else
    plot(i, 1, RED)
end

// Mirror drawing horizontally / vertically
mirror_h
    plot(2, 7, RED)
end
```

---

## Viewing PPM Output

PPM files can be viewed with:
- **GIMP** (File → Open)
- **IrfanView**
- **ImageMagick**: `display output.ppm`
- **Online**: upload to [Netpbm Viewer](https://paulcuth.me.uk/netpbm-viewer/)
- Convert to PNG: `convert output.ppm output.png`
