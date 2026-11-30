import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator, IRModule
from compiler.optimizer import IROptimizer
from compiler.debugger import GPXDebugger
from compiler.repl import GPXRepl


class TestDebuggerAndTimeTravel(unittest.TestCase):
    def test_debugger_forward_and_reverse_stepping(self):
        code = """
        fn main() -> int {
            let a: int = 10;
            let b: int = 20;
            let c: int = a + b;
            return c;
        }
        """
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)

        dbg = GPXDebugger(ir_mod, entry_point="main")
        self.assertEqual(dbg.pc, 0)
        self.assertEqual(len(dbg.history), 0)

        # Step 1: t0 = 10
        dbg.step_instruction()
        self.assertEqual(dbg.pc, 1)
        self.assertEqual(len(dbg.history), 1)

        # Step 2: a = t0
        dbg.step_instruction()
        self.assertEqual(dbg.pc, 2)
        self.assertIn("a", dbg.env)
        self.assertEqual(dbg.env["a"], 10)

        # Step 3: t1 = 20
        dbg.step_instruction()
        self.assertEqual(dbg.pc, 3)

        # Step 4: b = t1
        dbg.step_instruction()
        self.assertEqual(dbg.pc, 4)
        self.assertIn("b", dbg.env)
        self.assertEqual(dbg.env["b"], 20)

        # Now test TIME-TRAVEL: Step backward in time!
        # Revert step 4 -> b should no longer be defined in environment
        undone = dbg.restore_snapshot()
        self.assertTrue(undone)
        self.assertEqual(dbg.pc, 3)
        self.assertNotIn("b", dbg.env)
        self.assertIn("a", dbg.env)

        # Revert step 3
        dbg.restore_snapshot()
        self.assertEqual(dbg.pc, 2)

        # Revert step 2 -> a should no longer be defined
        dbg.restore_snapshot()
        self.assertEqual(dbg.pc, 1)
        self.assertNotIn("a", dbg.env)

        # Revert back to beginning (PC: 0)
        dbg.restore_snapshot()
        self.assertEqual(dbg.pc, 0)
        self.assertEqual(len(dbg.history), 0)

        # Stepping forward again
        dbg.step_instruction()
        self.assertEqual(dbg.pc, 1)

    def test_debugger_heap_allocation_and_free(self):
        code = """
        #include <memory.gpx>

        fn main() -> int {
            let p: *int = malloc(16);
            free(p);
            return 0;
        }
        """
        from compiler.preprocessor import Preprocessor
        expanded = Preprocessor().process(code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)

        dbg = GPXDebugger(ir_mod, entry_point="main")

        # Step until after malloc
        while dbg.pc < len(dbg.current_func.instructions):
            dbg.step_instruction()
            if "p" in dbg.env and dbg.env["p"] is not None:
                break

        # Check heap has active block #1
        self.assertIn(1, dbg.vm.heap)
        block = dbg.vm.heap[1]
        self.assertFalse(block.freed)
        self.assertEqual(block.size, 16)

        # Step until after free
        while dbg.pc < len(dbg.current_func.instructions):
            dbg.step_instruction()
            if block.freed:
                break

        self.assertTrue(block.freed)

        # Now TIME-TRAVEL rewind to before the free!
        dbg.restore_snapshot()
        # The block in restored VM heap should be ACTIVE again!
        restored_block = dbg.vm.heap[1]
        self.assertFalse(restored_block.freed)


class TestGPXReplEngine(unittest.TestCase):
    def test_repl_expression_eval(self):
        repl = GPXRepl()
        # Evaluate arithmetic expression
        repl._eval_input("25 + 75")
        # Evaluate string expression
        repl._eval_input('"GPX " + "Language"')

    def test_repl_let_declarations_and_persistence(self):
        repl = GPXRepl()
        repl._eval_input("let count = 42;")
        self.assertIn("let count = 42;", repl.accumulated_source_prefix)

    def test_repl_function_registration(self):
        repl = GPXRepl()
        fn_code = """
        fn multiply(x: int, y: int) -> int {
            return x * y;
        }
        """
        repl._eval_input(fn_code)
        self.assertIn("multiply", repl.vm.functions)

        # Call the registered function
        repl._eval_input("multiply(6, 7)")


if __name__ == "__main__":
    unittest.main()
