#!/usr/bin/env python3
"""WEB-16 assembler and interpreter.

WEB-16 is a small 16-bit, word-addressed assembly language inspired by
Spider-Man's web-shooters and spider-sense.  This file has no third-party
dependencies and can assemble, run, or dump machine words.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

MEMORY_SIZE = 0x1000
MASK16 = 0xFFFF
FLAG_Z, FLAG_N, FLAG_C, FLAG_V = 1, 2, 4, 8


class Web16Error(Exception):
    """Base class for assembler and simulator errors."""


class AssemblerError(Web16Error):
    pass


class SimulatorError(Web16Error):
    pass


def parse_number(token: str, *, bits: int, signed: bool = False) -> int:
    """Parse decimal, hexadecimal, binary, or a signed literal."""
    try:
        value = int(token, 0) if not token.startswith("%") else int(token[1:], 2)
    except ValueError as exc:
        raise AssemblerError(f"invalid number '{token}'") from exc
    low = -(1 << (bits - 1)) if signed else 0
    high = (1 << (bits - 1)) - 1 if signed else (1 << bits) - 1
    if not low <= value <= high:
        raise AssemblerError(f"value {value} does not fit in {bits} bits")
    return value & ((1 << bits) - 1)


def register(token: str) -> int:
    match = re.fullmatch(r"R(\d+)", token.upper())
    if not match or not 0 <= int(match.group(1)) <= 15:
        raise AssemblerError(
            f"invalid register {token}. Valid registers are R0 through R15."
        )
    return int(match.group(1))


def split_operands(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]


def strip_comment(line: str) -> str:
    return line.split(";", 1)[0].strip()


@dataclass
class SourceLine:
    address: int
    text: str
    line_number: int


class Assembler:
    OPCODES = {
        "NOP": 0x0, "MOV": 0x1, "LDI": 0x2, "ADD": 0x3,
        "SUB": 0x4, "AND": 0x5, "OR": 0x6, "XOR": 0x7,
        "SHL": 0x8, "LD": 0x9, "ST": 0xA, "JMP": 0xB,
        "JZ": 0xC, "JN": 0xD, "CALL": 0xE,
    }
    EXT = {"RET": 0x0, "IN": 0x1, "OUT": 0x2, "CMP": 0x3, "HALT": 0x4}

    def __init__(self) -> None:
        self.labels: dict[str, int] = {}
        self.lines: list[SourceLine] = []
        self.words: list[int] = []

    def assemble(self, source: str) -> list[int]:
        self.labels.clear()
        self.lines.clear()
        self.words.clear()
        address = 0
        for line_number, raw in enumerate(source.splitlines(), 1):
            text = strip_comment(raw)
            if not text:
                continue
            while True:
                label_match = re.match(r"^([A-Za-z_][\w]*):\s*(.*)$", text)
                if not label_match:
                    break
                label = label_match.group(1)
                if label in self.labels:
                    raise AssemblerError(f"line {line_number}: duplicate label '{label}'")
                self.labels[label] = address
                text = label_match.group(2).strip()
            if text:
                if address >= MEMORY_SIZE:
                    raise AssemblerError(f"line {line_number}: program exceeds memory")
                self.lines.append(SourceLine(address, text, line_number))
                address += 1
        for item in self.lines:
            try:
                self.words.append(self.encode(item.text))
            except AssemblerError as exc:
                raise AssemblerError(f"line {item.line_number}: {exc}") from exc
        return self.words[:]

    def value(self, token: str, bits: int, *, signed: bool = False) -> int:
        if token in self.labels:
            value = self.labels[token]
            if not 0 <= value < (1 << bits):
                raise AssemblerError(f"address {value:#x} does not fit in {bits} bits")
            return value
        if re.fullmatch(r"[A-Za-z_][\w]*", token):
            raise AssemblerError(f"undefined label '{token}'")
        return parse_number(token, bits=bits, signed=signed)

    @staticmethod
    def expect(args: list[str], count: int, mnemonic: str) -> None:
        if len(args) != count:
            raise AssemblerError(f"{mnemonic} requires {count} operand(s)")

    def encode(self, text: str) -> int:
        parts = text.split(None, 1)
        mnemonic = parts[0].upper()
        args = split_operands(parts[1]) if len(parts) == 2 else []
        if mnemonic == "NOP":
            self.expect(args, 0, mnemonic); return 0x0000
        if mnemonic == "MOV":
            self.expect(args, 2, mnemonic); return (1 << 12) | (register(args[0]) << 8) | (register(args[1]) << 4)
        if mnemonic == "LDI":
            self.expect(args, 2, mnemonic); return (2 << 12) | (register(args[0]) << 8) | parse_number(args[1], bits=8, signed=True)
        if mnemonic in {"ADD", "SUB", "AND", "OR", "XOR"}:
            self.expect(args, 3, mnemonic)
            return (self.OPCODES[mnemonic] << 12) | (register(args[0]) << 8) | (register(args[1]) << 4) | register(args[2])
        if mnemonic == "SHL":
            self.expect(args, 3, mnemonic); return (8 << 12) | (register(args[0]) << 8) | (register(args[1]) << 4) | parse_number(args[2], bits=4)
        if mnemonic in {"LD", "ST"}:
            self.expect(args, 2, mnemonic)
            match = re.fullmatch(r"\[(R\d+)(?:\s*([+-])\s*(\d+))?\]", args[1], re.I)
            if not match:
                raise AssemblerError("expected memory operand such as [R2+0]")
            base = register(match.group(1))
            amount = int(match.group(3) or 0)
            offset = amount if match.group(2) != "-" else -amount
            offset = parse_number(str(offset), bits=4, signed=True)
            first = register(args[0])
            return (self.OPCODES[mnemonic] << 12) | (first << 8) | (base << 4) | offset
        if mnemonic in {"JMP", "JZ", "JN", "CALL"}:
            self.expect(args, 1, mnemonic); return (self.OPCODES[mnemonic] << 12) | self.value(args[0], 12)
        if mnemonic == "RET" or mnemonic == "HALT":
            self.expect(args, 0, mnemonic); return (0xF << 12) | (self.EXT[mnemonic] << 8)
        if mnemonic == "IN":
            self.expect(args, 2, mnemonic); return (0xF << 12) | (1 << 8) | (register(args[0]) << 4) | parse_number(args[1], bits=4)
        if mnemonic == "OUT":
            self.expect(args, 2, mnemonic); return (0xF << 12) | (2 << 8) | (register(args[1]) << 4) | parse_number(args[0], bits=4)
        if mnemonic == "CMP":
            self.expect(args, 2, mnemonic); return (0xF << 12) | (3 << 8) | (register(args[0]) << 4) | register(args[1])
        raise AssemblerError(f"unknown instruction '{mnemonic}'")


class Machine:
    def __init__(self, words: list[int], *, inputs: dict[int, list[int]] | None = None) -> None:
        if len(words) > MEMORY_SIZE:
            raise SimulatorError("program exceeds memory")
        self.memory = [0] * MEMORY_SIZE
        self.memory[:len(words)] = words
        self.reg = [0] * 16
        self.reg[14] = MEMORY_SIZE - 1
        self.pc = 0
        self.flags = 0
        self.halted = False
        self.outputs: list[str] = []
        self.inputs = {port: list(values) for port, values in (inputs or {}).items()}
        self.steps = 0

    def set_flags(self, result: int, carry: bool = False, overflow: bool = False) -> None:
        result &= MASK16
        self.flags = (FLAG_Z if result == 0 else 0) | (FLAG_N if result & 0x8000 else 0)
        if carry: self.flags |= FLAG_C
        if overflow: self.flags |= FLAG_V

    def read_input(self, port: int) -> int:
        queue = self.inputs.get(port, [])
        if not queue:
            raise SimulatorError(f"no input available on port {port}")
        return queue.pop(0) & MASK16

    def output(self, port: int, value: int) -> None:
        if port == 0:
            self.outputs.append(chr(value & 0xFF))
        elif port == 1:
            number = value if value < 0x8000 else value - 0x10000
            self.outputs.append(str(number))
        else:
            self.outputs.append(f"[port {port}: {value:#06x}]")

    def step(self) -> None:
        if self.halted:
            return
        if not 0 <= self.pc < MEMORY_SIZE:
            raise SimulatorError(f"program counter {self.pc:#x} is outside memory")
        instruction = self.memory[self.pc]
        self.pc = (self.pc + 1) & MASK16
        op = instruction >> 12
        rd, ra, rb = (instruction >> 8) & 15, (instruction >> 4) & 15, instruction & 15
        if op == 0: return
        if op == 1: self.reg[rd] = self.reg[ra]; return
        if op == 2:
            immediate = instruction & 0xFF
            # LDI sign-extends its 8-bit literal so values such as -1 can
            # conveniently be used for decrementing counters.
            self.reg[rd] = immediate | 0xFF00 if immediate & 0x80 else immediate
            return
        if op in {3, 4, 5, 6, 7}:
            a, b = self.reg[ra], self.reg[rb]
            if op == 3:
                result = a + b; carry = result > MASK16; signed = (a if a < 0x8000 else a - 0x10000) + (b if b < 0x8000 else b - 0x10000); overflow = not -0x8000 <= signed <= 0x7FFF
            elif op == 4:
                result = a - b; carry = a >= b; signed = (a if a < 0x8000 else a - 0x10000) - (b if b < 0x8000 else b - 0x10000); overflow = not -0x8000 <= signed <= 0x7FFF
            elif op == 5: result, carry, overflow = a & b, False, False
            elif op == 6: result, carry, overflow = a | b, False, False
            else: result, carry, overflow = a ^ b, False, False
            self.reg[rd] = result & MASK16; self.set_flags(result, carry, overflow); return
        if op == 8:
            amount = rb; value = self.reg[ra]; result = (value << amount) & MASK16; carry = bool(value & (1 << (16 - amount))) if amount else False
            self.reg[rd] = result; self.set_flags(result, carry); return
        if op in {9, 10}:
            offset = rb if rb < 8 else rb - 16; address = (self.reg[ra] + offset) & MASK16
            if address >= MEMORY_SIZE: raise SimulatorError(f"memory address {address:#x} is outside memory")
            if op == 9: self.reg[rd] = self.memory[address]
            else: self.memory[address] = self.reg[rd]
            return
        if op in {11, 12, 13, 14}:
            address = instruction & 0xFFF
            if op == 11: self.pc = address
            elif op == 12 and self.flags & FLAG_Z: self.pc = address
            elif op == 13 and self.flags & FLAG_N: self.pc = address
            else:
                if op == 14:
                    if self.reg[14] == 0: raise SimulatorError("stack overflow")
                    self.reg[14] -= 1; self.memory[self.reg[14]] = self.pc; self.pc = address
            return
        if op == 15:
            sub = (instruction >> 8) & 15
            if sub == 0:
                if self.reg[14] >= MEMORY_SIZE - 1: raise SimulatorError("stack underflow")
                self.pc = self.memory[self.reg[14]]; self.reg[14] += 1
            elif sub == 1: self.reg[rd] = self.read_input(rb)
            elif sub == 2: self.output(rb, self.reg[ra])
            elif sub == 3:
                a, b = self.reg[ra], self.reg[rb]; result = a - b; signed = (a if a < 0x8000 else a - 0x10000) - (b if b < 0x8000 else b - 0x10000)
                self.set_flags(result, a >= b, not -0x8000 <= signed <= 0x7FFF)
            elif sub == 4: self.halted = True
            else: raise SimulatorError(f"unknown extended opcode {sub}")
            return
        raise SimulatorError(f"unknown opcode {op}")

    def run(self, max_steps: int = 100000) -> str:
        while not self.halted:
            if self.steps >= max_steps: raise SimulatorError("step limit exceeded; possible infinite loop")
            self.step(); self.steps += 1
        return "".join(self.outputs)


def assemble_file(path: str) -> list[int]:
    return Assembler().assemble(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WEB-16 assembler/interpreter")
    parser.add_argument("file")
    parser.add_argument("--dump", action="store_true", help="print encoded machine words")
    parser.add_argument("--max-steps", type=int, default=100000)
    args = parser.parse_args(argv)
    try:
        words = assemble_file(args.file)
        if args.dump:
            for address, word in enumerate(words): print(f"{address:04X}: {word:04X}")
        machine = Machine(words)
        output = machine.run(args.max_steps)
        print(output, end="" if output.endswith("\n") else "\n")
        return 0
    except Web16Error as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
