WEB-16 WORKING IMPLEMENTATION
=============================

WEB-16 is a runnable Python assembler and interpreter for the custom Spider-Man-themed assembly language. It uses only the Python standard library.

FILES
-----
web16.py              Assembler, encoder, simulator, and command-line interface
examples.asm          Example 1: prints WEB!
example_memory.asm    Example 2: stores and loads 42
example_countdown.asm Example 3: prints 321 using a loop and flags
test_web16.py         17 automated unit tests, including invalid input

REQUIREMENTS
------------
Python 3.10 or newer.

RUN INSTRUCTIONS
----------------
Run Example 1:
    python3 web16.py examples.asm

Expected output:
    WEB!

Run Example 2:
    python3 web16.py example_memory.asm

Expected output:
    42

Run Example 3:
    python3 web16.py example_countdown.asm

Expected output:
    321

Run the assembler and also display machine words:
    python3 web16.py example_countdown.asm --dump

Run all automated tests:
    python3 -m unittest -v test_web16.py

The command exits with status 0 when a program succeeds and status 1 when assembly or simulation fails.

IMPLEMENTED CORE
-----------------
NOP, MOV, LDI, ADD, SUB, AND, OR, XOR, SHL, LD, ST, JMP, JZ, JN, CALL, RET, IN, OUT, CMP, and HALT.

The machine has 16 16-bit registers, 4096 words of memory, four flags (Z/N/C/V), a downward-growing stack, labels, comments, decimal/hex/binary literals, memory operands, and I/O ports. LDI sign-extends its 8-bit literal, so LDI R1, -1 produces 0xFFFF.

TEST RESULTS
------------
17 tests pass. The tests cover no-op and halt behavior, immediate values, text output, number output, arithmetic, logic, memory, conditional branching, loops, CALL/RET, input, invalid registers, invalid immediates, undefined labels, duplicate labels, invalid memory offsets, and infinite-loop protection.

PROOF-OF-CONCEPT
-----------------
The countdown example demonstrates a complete program flow:
1. Load initial values into registers.
2. Output a number through I/O port 1.
3. Decrement with ADD and -1.
4. Compare with CMP, which sets the zero flag.
5. Use JZ and JMP for control flow.
6. Stop with HALT.

PROGRESS REPORT
---------------
Completed:
- Implemented the approved WEB-16 instruction set.
- Implemented two-pass label resolution.
- Implemented binary machine-word encoding.
- Implemented the interpreter and memory model.
- Implemented registers, flags, stack, CALL, RET, and I/O.
- Ran all three example programs successfully.
- Added and ran 17 automated tests, including invalid input tests.
- Added command-line error reporting and step-limit protection.

Blocked:
- None for the current proof of concept.

Remaining optional work:
- Add a graphical debugger.
- Add a disassembler that converts machine words back to assembly.
- Add more Spider-Man-themed I/O devices, such as a web-tension sensor.
