import unittest

from web16 import Assembler, AssemblerError, Machine, SimulatorError


def run(source, inputs=None):
    words = Assembler().assemble(source)
    return Machine(words, inputs=inputs).run()


class Web16Tests(unittest.TestCase):
    def test_nop_and_halt(self):
        self.assertEqual(run("NOP\nHALT"), "")

    def test_ldi_and_number_output(self):
        self.assertEqual(run("LDI R1, 42\nOUT 1, R1\nHALT"), "42")

    def test_ascii_output(self):
        self.assertEqual(run("LDI R1, 65\nOUT 0, R1\nHALT"), "A")

    def test_arithmetic(self):
        self.assertEqual(run("LDI R1, 7\nLDI R2, 5\nADD R3, R1, R2\nOUT 1, R3\nHALT"), "12")

    def test_subtraction(self):
        self.assertEqual(run("LDI R1, 7\nLDI R2, 5\nSUB R3, R1, R2\nOUT 1, R3\nHALT"), "2")

    def test_logic(self):
        self.assertEqual(run("LDI R1, 12\nLDI R2, 10\nAND R3, R1, R2\nOUT 1, R3\nHALT"), "8")

    def test_memory(self):
        source = "LDI R1, 42\nLDI R2, 0x7F\nST R1, [R2+0]\nLD R3, [R2+0]\nOUT 1, R3\nHALT"
        self.assertEqual(run(source), "42")

    def test_conditional_branch(self):
        source = "LDI R1, 0\nCMP R1, R1\nJZ yes\nLDI R2, 99\nyes: OUT 1, R1\nHALT"
        self.assertEqual(run(source), "0")

    def test_loop(self):
        source = "LDI R0, 3\nLDI R1, -1\nLDI R2, 0\nloop: OUT 1, R0\nADD R0, R0, R1\nCMP R0, R2\nJZ done\nJMP loop\ndone: HALT"
        self.assertEqual(run(source), "321")

    def test_call_and_return(self):
        source = "CALL show\nHALT\nshow: LDI R1, 7\nOUT 1, R1\nRET"
        self.assertEqual(run(source), "7")

    def test_input(self):
        self.assertEqual(run("IN R1, 2\nOUT 1, R1\nHALT", {2: [9]}), "9")

    def test_invalid_register(self):
        with self.assertRaisesRegex(AssemblerError, "invalid register"):
            Assembler().assemble("LDI R16, 1")

    def test_invalid_immediate(self):
        with self.assertRaisesRegex(AssemblerError, "does not fit"):
            Assembler().assemble("LDI R1, 300")

    def test_undefined_label(self):
        with self.assertRaisesRegex(AssemblerError, "undefined label"):
            Assembler().assemble("JMP missing")

    def test_duplicate_label(self):
        with self.assertRaisesRegex(AssemblerError, "duplicate label"):
            Assembler().assemble("again: NOP\nagain: HALT")

    def test_invalid_memory_offset(self):
        with self.assertRaisesRegex(AssemblerError, "does not fit"):
            Assembler().assemble("LD R1, [R2+12]")

    def test_step_limit(self):
        with self.assertRaisesRegex(SimulatorError, "step limit"):
            words = Assembler().assemble("JMP 0")
            Machine(words).run(max_steps=10)


if __name__ == "__main__":
    unittest.main()
