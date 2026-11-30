import unittest
import subprocess
import tempfile
import os
from pathlib import Path

from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine, VMError
from compiler.backends.codegen_c import CCodeGen
from compiler.optimizer import IROptimizer


class TestDynamicMemory(unittest.TestCase):
    def _run_vm(self, source_code: str):
        processed = Preprocessor().process(source_code)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        vm = IRVirtualMachine(opt_module)
        ret = vm.run()
        return ret, vm.output_log

    def _compile_c(self, source_code: str) -> str:
        processed = Preprocessor().process(source_code)
        tokens = Lexer(processed).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().visit(ast)
        ir_module = IRGenerator().generate(ast)
        opt_module = IROptimizer().optimize(ir_module)
        c_code = CCodeGen().generate(opt_module)
        return c_code

    def _compile_and_run_native_c(self, source_code: str) -> str:
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No native C compiler found on host system")

        c_code = self._compile_c(source_code)
        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "prog.c"
            exe_file = Path(tmp_dir) / ("prog.exe" if os.name == "nt" else "prog")
            c_file.write_text(c_code, encoding="utf-8")

            compile_cmd = [cc, str(c_file), "-O2", "-o", str(exe_file)]
            comp_res = subprocess.run(compile_cmd, capture_output=True, text=True)
            self.assertEqual(comp_res.returncode, 0, f"C compilation failed: {comp_res.stderr}\nCode:\n{c_code}")

            run_res = subprocess.run([str(exe_file)], capture_output=True, text=True, timeout=5)
            return run_res.stdout.splitlines()

    # -------------------------------------------------------------
    # 1. sizeof Operator Tests
    # -------------------------------------------------------------

    def test_sizeof_primitives(self):
        source = """
        fn main(): int {
            let s_byte: int = sizeof(byte);
            let s_short: int = sizeof(short);
            let s_int: int = sizeof(int);
            let s_long: int = sizeof(long);
            let s_char: int = sizeof(char);
            let s_float: int = sizeof(float);
            let s_double: int = sizeof(double);
            let s_bool: int = sizeof(bool);
            let s_str: int = sizeof(string);
            let s_void: int = sizeof(void);
            
            print(s_byte);
            print(s_short);
            print(s_int);
            print(s_long);
            print(s_char);
            print(s_float);
            print(s_double);
            print(s_bool);
            print(s_str);
            print(s_void);
            return 0;
        }
        """
        _, logs = self._run_vm(source)
        self.assertEqual(logs, ["1", "2", "4", "8", "1", "4", "8", "1", "8", "0"])

    def test_sizeof_pointers_and_arrays(self):
        source = """
        fn main(): int {
            let s_ptr_int: int = sizeof(*int);
            let s_ptr_void: int = sizeof(*void);
            let s_arr_int: int = sizeof([int; 10]);
            let s_arr_char: int = sizeof([char; 24]);
            print(s_ptr_int);
            print(s_ptr_void);
            print(s_arr_int);
            print(s_arr_char);
            return 0;
        }
        """
        _, logs = self._run_vm(source)
        self.assertEqual(logs, ["8", "8", "40", "24"])

    def test_sizeof_struct_and_union(self):
        source = """
        struct Point3D {
            x: int,
            y: int,
            z: int
        }
        union Payload {
            i: int,
            d: double
        }
        fn main(): int {
            let s_st: int = sizeof(Point3D);
            let s_un: int = sizeof(Payload);
            print(s_st);
            print(s_un);
            return 0;
        }
        """
        _, logs = self._run_vm(source)
        self.assertEqual(logs, ["12", "8"])

    def test_sizeof_expressions(self):
        source = """
        struct Vec2 {
            x: float,
            y: float
        }
        fn main(): int {
            let a: int = 42;
            let sz_a: int = sizeof(a);
            let v: Vec2;
            let sz_v: int = sizeof(v);
            let pv: *Vec2 = &v;
            let sz_pv: int = sizeof(pv);
            let sz_deref: int = sizeof(*pv);
            print(sz_a);
            print(sz_v);
            print(sz_pv);
            print(sz_deref);
            return 0;
        }
        """
        _, logs = self._run_vm(source)
        self.assertEqual(logs, ["4", "8", "8", "8"])

    # -------------------------------------------------------------
    # 2. Dynamic Memory Diagnostics
    # -------------------------------------------------------------

    def test_unimported_memory_operations_rejected(self):
        source = """
        fn main(): int {
            let p: *void = malloc(32);
            return 0;
        }
        """
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        with self.assertRaises(SemanticError) as ctx:
            SemanticAnalyzer().visit(ast)
        self.assertIn("Dynamic memory operations require '#include <memory.gpx>'", str(ctx.exception))

    # -------------------------------------------------------------
    # 3. Dynamic Heap Routines: malloc, free, calloc, realloc
    # -------------------------------------------------------------

    def test_malloc_and_free_primitive(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let p: *int = malloc(sizeof(int));
            *p = 1337;
            let val: int = *p;
            print(val);
            free(p);
            return val;
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 1337)
        self.assertEqual(logs, ["1337"])

    def test_dynamic_array_allocation(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let n: int = 5;
            let arr: *int = malloc(sizeof(int) * n);
            for i in 0..n {
                arr[i] = (i + 1) * 10;
            }
            let sum: int = 0;
            for i in 0..n {
                sum = sum + arr[i];
            }
            print(sum);
            free(arr);
            return sum;
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 150)
        self.assertEqual(logs, ["150"])

    def test_singly_linked_list(self):
        source = """
        #include <memory.gpx>

        struct Node {
            val: int,
            next: *Node
        }

        fn main(): int {
            let n1: *Node = malloc(sizeof(Node));
            let n2: *Node = malloc(sizeof(Node));
            let n3: *Node = malloc(sizeof(Node));

            n1->val = 100;
            n1->next = n2;

            n2->val = 200;
            n2->next = n3;

            n3->val = 300;
            n3->next = null;

            let total: int = 0;
            let curr: *Node = n1;
            while curr != null {
                total = total + curr->val;
                curr = curr->next;
            }

            print(total);
            free(n1);
            free(n2);
            free(n3);
            return total;
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 600)
        self.assertEqual(logs, ["600"])

    def test_calloc_zero_init(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let count: int = 4;
            let arr: *int = calloc(count, sizeof(int));
            let sum: int = 0;
            for i in 0..count {
                sum = sum + arr[i];
            }
            print(sum); // Should be 0
            arr[0] = 7;
            arr[1] = 8;
            arr[2] = 9;
            arr[3] = 10;
            sum = arr[0] + arr[1] + arr[2] + arr[3];
            print(sum); // 34
            free(arr);
            return sum;
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 34)
        self.assertEqual(logs, ["0", "34"])

    def test_realloc_buffer(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let arr: *int = malloc(sizeof(int) * 3);
            arr[0] = 10;
            arr[1] = 20;
            arr[2] = 30;

            let arr2: *int = realloc(arr, sizeof(int) * 6);
            arr2[3] = 40;
            arr2[4] = 50;
            arr2[5] = 60;

            let total: int = 0;
            for i in 0..6 {
                total = total + arr2[i];
            }
            print(total); // 210
            free(arr2);
            return total;
        }
        """
        ret, logs = self._run_vm(source)
        self.assertEqual(ret, 210)
        self.assertEqual(logs, ["210"])

    def test_memcpy_memset_memcmp(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let a: *int = malloc(sizeof(int) * 4);
            let b: *int = malloc(sizeof(int) * 4);

            for i in 0..4 {
                a[i] = (i + 1) * 5;
            }

            memcpy(b, a, sizeof(int) * 4);
            let cmp_res: int = memcmp(a, b, sizeof(int) * 4);
            print(cmp_res); // 0 (equal)

            memset(b, 0, sizeof(int) * 4);
            print(b[0]); // 0
            print(b[1]); // 0

            free(a);
            free(b);
            return 0;
        }
        """
        _, logs = self._run_vm(source)
        self.assertEqual(logs, ["0", "0", "0"])

    # -------------------------------------------------------------
    # 4. Memory Safety & Error Handling Tests in VM
    # -------------------------------------------------------------

    def test_vm_double_free_detected(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let p: *int = malloc(sizeof(int));
            *p = 50;
            free(p);
            free(p); // Double free
            return 0;
        }
        """
        with self.assertRaises(VMError) as ctx:
            self._run_vm(source)
        self.assertIn("Double-free error", str(ctx.exception))

    def test_vm_use_after_free_detected(self):
        source = """
        #include <memory.gpx>

        fn main(): int {
            let p: *int = malloc(sizeof(int));
            *p = 50;
            free(p);
            let x: int = *p; // Use after free
            return x;
        }
        """
        with self.assertRaises(VMError) as ctx:
            self._run_vm(source)
        self.assertIn("Use-after-free error", str(ctx.exception))

    # -------------------------------------------------------------
    # 5. Native C CodeGen Parity Tests
    # -------------------------------------------------------------

    def test_native_c_dynamic_array(self):
        source = """
        #include <memory.gpx>

        fn main(): void {
            let n: int = 5;
            let arr: *int = malloc(sizeof(int) * n);
            for i in 0..n {
                arr[i] = (i + 1) * 11;
            }
            let sum: int = 0;
            for i in 0..n {
                sum = sum + arr[i];
            }
            print(sum);
            free(arr);
        }
        """
        c_lines = self._compile_and_run_native_c(source)
        self.assertEqual(c_lines, ["165"])

    def test_native_c_linked_list(self):
        source = """
        #include <memory.gpx>

        struct Node {
            val: int,
            next: *Node
        }

        fn main(): void {
            let n1: *Node = malloc(sizeof(Node));
            let n2: *Node = malloc(sizeof(Node));
            let n3: *Node = malloc(sizeof(Node));

            n1->val = 111;
            n1->next = n2;
            n2->val = 222;
            n2->next = n3;
            n3->val = 333;
            n3->next = null;

            let total: int = 0;
            let curr: *Node = n1;
            while curr != null {
                total = total + curr->val;
                curr = curr->next;
            }

            print(total);
            free(n1);
            free(n2);
            free(n3);
        }
        """
        c_lines = self._compile_and_run_native_c(source)
        self.assertEqual(c_lines, ["666"])


if __name__ == "__main__":
    unittest.main()
