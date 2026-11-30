import unittest
import os
import sys
import subprocess
import tempfile
from pathlib import Path

from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.optimizer import IROptimizer
from compiler.ir_vm import IRVirtualMachine
from compiler.backends.codegen_c import CCodeGen
from compiler.preprocessor import Preprocessor


class TestDSAStandardLibrary(unittest.TestCase):
    def run_gpx(self, source_code: str) -> list:
        prep = Preprocessor()
        expanded = prep.process(source_code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        opt_mod = IROptimizer().optimize(ir_mod)
        vm = IRVirtualMachine(opt_mod)
        vm.run()
        return vm.output_log

    def compile_and_run_native(self, source_code: str) -> str:
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            self.skipTest("No C compiler detected on host system.")
        prep = Preprocessor()
        expanded = prep.process(source_code)
        tokens = Lexer(expanded).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir_mod = IRGenerator().generate(ast)
        opt_mod = IROptimizer().optimize(ir_mod)
        c_code = CCodeGen().generate(opt_mod)

        with tempfile.TemporaryDirectory() as tmp_dir:
            c_file = Path(tmp_dir) / "prog.c"
            c_file.write_text(c_code, encoding="utf-8")
            bin_ext = ".exe" if sys.platform == "win32" else ""
            out_bin = Path(tmp_dir) / f"prog{bin_ext}"
            res = CCodeGen.compile_to_binary(c_file, out_bin)
            self.assertEqual(res.returncode, 0, f"Compilation failed: {res.stderr}\nCode:\n{c_code}")
            run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=10)
            self.assertEqual(run_res.returncode, 0, f"Execution failed: {run_res.stderr}")
            return run_res.stdout.strip()

    # -------------------------------------------------------------------------
    # 1. Dynamic Array (Vector / List)
    # -------------------------------------------------------------------------
    def test_dynamic_list(self):
        code = """
        #include <list.gpx>
        let l = list_create(2)
        list_push(l, 10)
        list_push(l, 20)
        list_push(l, 30)
        print("Len:", list_len(l))
        print("Get 0:", list_get(l, 0))
        print("Get 1:", list_get(l, 1))
        print("Get 2:", list_get(l, 2))
        list_set(l, 1, 99)
        print("Pop:", list_pop(l))
        print("New 1:", list_get(l, 1))
        print("Final Len:", list_len(l))
        list_free(l)
        """
        expected = [
            "Len: 3",
            "Get 0: 10",
            "Get 1: 20",
            "Get 2: 30",
            "Pop: 30",
            "New 1: 99",
            "Final Len: 2"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 2. Doubly-Linked List
    # -------------------------------------------------------------------------
    def test_doubly_linked_list(self):
        code = """
        #include <linkedlist.gpx>
        let ll = ll_create()
        ll_push_back(ll, 20)
        ll_push_front(ll, 10)
        ll_push_back(ll, 30)
        print("Len:", ll_len(ll))
        print("Front:", ll_get(ll, 0))
        print("Mid:", ll_get(ll, 1))
        print("Back:", ll_get(ll, 2))
        print("Has 20:", ll_contains(ll, 20))
        print("Has 99:", ll_contains(ll, 99))
        print("Pop Front:", ll_pop_front(ll))
        print("Pop Back:", ll_pop_back(ll))
        print("Remaining Len:", ll_len(ll))
        print("Remaining Val:", ll_get(ll, 0))
        ll_free(ll)
        """
        expected = [
            "Len: 3",
            "Front: 10",
            "Mid: 20",
            "Back: 30",
            "Has 20: true",
            "Has 99: false",
            "Pop Front: 10",
            "Pop Back: 30",
            "Remaining Len: 1",
            "Remaining Val: 20"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 3. LIFO Stack
    # -------------------------------------------------------------------------
    def test_stack(self):
        code = """
        #include <stack.gpx>
        let s = stack_create(4)
        print("Empty:", stack_is_empty(s))
        stack_push(s, 111)
        stack_push(s, 222)
        stack_push(s, 333)
        print("Len:", stack_len(s))
        print("Peek:", stack_peek(s))
        print("Pop 1:", stack_pop(s))
        print("Pop 2:", stack_pop(s))
        print("Peek:", stack_peek(s))
        print("Empty:", stack_is_empty(s))
        stack_free(s)
        """
        expected = [
            "Empty: true",
            "Len: 3",
            "Peek: 333",
            "Pop 1: 333",
            "Pop 2: 222",
            "Peek: 111",
            "Empty: false"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 4. FIFO Queue (Ring Buffer)
    # -------------------------------------------------------------------------
    def test_queue(self):
        code = """
        #include <queue.gpx>
        let q = queue_create(4)
        print("Empty:", queue_is_empty(q))
        queue_enqueue(q, 100)
        queue_enqueue(q, 200)
        queue_enqueue(q, 300)
        print("Len:", queue_len(q))
        print("Peek:", queue_peek(q))
        print("Deq 1:", queue_dequeue(q))
        print("Deq 2:", queue_dequeue(q))
        queue_enqueue(q, 400)
        print("Peek:", queue_peek(q))
        print("Deq 3:", queue_dequeue(q))
        print("Deq 4:", queue_dequeue(q))
        print("Empty:", queue_is_empty(q))
        queue_free(q)
        """
        expected = [
            "Empty: true",
            "Len: 3",
            "Peek: 100",
            "Deq 1: 100",
            "Deq 2: 200",
            "Peek: 300",
            "Deq 3: 300",
            "Deq 4: 400",
            "Empty: true"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 5. Binary Search Tree (BST)
    # -------------------------------------------------------------------------
    def test_binary_search_tree(self):
        code = """
        #include <tree.gpx>
        let t = bst_create()
        print("Empty:", bst_is_empty(t))
        bst_insert(t, 50)
        bst_insert(t, 30)
        bst_insert(t, 70)
        bst_insert(t, 20)
        bst_insert(t, 40)
        bst_insert(t, 60)
        bst_insert(t, 80)
        print("Count:", bst_count(t))
        print("Search 40:", bst_search(t, 40))
        print("Search 99:", bst_search(t, 99))
        print("Min:", bst_min(t))
        print("Max:", bst_max(t))
        bst_free(t)
        """
        expected = [
            "Empty: true",
            "Count: 7",
            "Search 40: true",
            "Search 99: false",
            "Min: 20",
            "Max: 80"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 6. Hash Map
    # -------------------------------------------------------------------------
    def test_hash_map(self):
        code = """
        #include <hashmap.gpx>
        let m = map_create(8)
        map_put(m, "apple", 100)
        map_put(m, "banana", 200)
        map_put(m, "cherry", 300)
        print("Len:", map_len(m))
        print("Apple:", map_get(m, "apple"))
        print("Banana:", map_get(m, "banana"))
        print("Cherry:", map_get(m, "cherry"))
        print("Has Orange:", map_has(m, "orange"))
        print("Remove Banana:", map_remove(m, "banana"))
        print("Has Banana:", map_has(m, "banana"))
        print("Len After Remove:", map_len(m))
        map_free(m)
        """
        expected = [
            "Len: 3",
            "Apple: 100",
            "Banana: 200",
            "Cherry: 300",
            "Has Orange: false",
            "Remove Banana: true",
            "Has Banana: false",
            "Len After Remove: 2"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 7. Graph (Adjacency Matrix, BFS, DFS)
    # -------------------------------------------------------------------------
    def test_graph(self):
        code = """
        #include <graph.gpx>
        #include <memory.gpx>
        let g = graph_create(5, false)
        graph_add_edge(g, 0, 1, 1)
        graph_add_edge(g, 0, 2, 1)
        graph_add_edge(g, 1, 3, 1)
        graph_add_edge(g, 2, 4, 1)
        print("Has Edge 0-1:", graph_has_edge(g, 0, 1))
        print("Has Edge 1-4:", graph_has_edge(g, 1, 4))
        print("Degree 0:", graph_degree(g, 0))
        
        let bfs_out: *int = malloc(5 * sizeof(int))
        let bfs_count: int = graph_bfs(g, 0, bfs_out)
        print("BFS Count:", bfs_count)
        print("BFS Node 0:", bfs_out[0])
        print("BFS Node 1:", bfs_out[1])
        print("BFS Node 2:", bfs_out[2])
        free(bfs_out)

        let dfs_out: *int = malloc(5 * sizeof(int))
        let dfs_count: int = graph_dfs(g, 0, dfs_out)
        print("DFS Count:", dfs_count)
        print("DFS Start:", dfs_out[0])
        free(dfs_out)
        graph_free(g)
        """
        expected = [
            "Has Edge 0-1: true",
            "Has Edge 1-4: false",
            "Degree 0: 2",
            "BFS Count: 5",
            "BFS Node 0: 0",
            "BFS Node 1: 1",
            "BFS Node 2: 2",
            "DFS Count: 5",
            "DFS Start: 0"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 8. Algorithms (Sorting, Searching & Utilities)
    # -------------------------------------------------------------------------
    def test_algorithms(self):
        code = """
        #include <algorithms.gpx>
        #include <memory.gpx>
        
        // Quicksort
        let arr1: *int = malloc(5 * sizeof(int))
        arr1[0] = 42; arr1[1] = 12; arr1[2] = 88; arr1[3] = 3; arr1[4] = 25;
        sort_quick(arr1, 5)
        print("Quick:", arr1[0], arr1[1], arr1[2], arr1[3], arr1[4])
        print("Binary Search 25:", search_binary(arr1, 5, 25))
        print("Binary Search 99:", search_binary(arr1, 5, 99))
        print("Min:", algo_min(arr1, 5))
        print("Max:", algo_max(arr1, 5))
        algo_reverse(arr1, 5)
        print("Reversed:", arr1[0], arr1[1], arr1[2], arr1[3], arr1[4])
        free(arr1)

        // Insertion sort
        let arr2: *int = malloc(4 * sizeof(int))
        arr2[0] = 9; arr2[1] = 4; arr2[2] = 7; arr2[3] = 1;
        sort_insertion(arr2, 4)
        print("Insertion:", arr2[0], arr2[1], arr2[2], arr2[3])
        free(arr2)

        // Bubble sort
        let arr3: *int = malloc(4 * sizeof(int))
        arr3[0] = 50; arr3[1] = 10; arr3[2] = 40; arr3[3] = 20;
        sort_bubble(arr3, 4)
        print("Bubble:", arr3[0], arr3[1], arr3[2], arr3[3])
        print("Linear Search 40:", search_linear(arr3, 4, 40))
        free(arr3)
        """
        expected = [
            "Quick: 3 12 25 42 88",
            "Binary Search 25: 2",
            "Binary Search 99: -1",
            "Min: 3",
            "Max: 88",
            "Reversed: 88 42 25 12 3",
            "Insertion: 1 4 7 9",
            "Bubble: 10 20 40 50",
            "Linear Search 40: 2"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)

    # -------------------------------------------------------------------------
    # 9. Storage Management (Memory Arena Allocator)
    # -------------------------------------------------------------------------
    def test_arena_allocator(self):
        code = """
        #include <pool.gpx>
        let a = arena_create(1024)
        print("Initial Used:", arena_used(a))
        let p1: *byte = arena_alloc(a, 64)
        print("After 64:", arena_used(a))
        let p2: *byte = arena_alloc(a, 128)
        print("After 128:", arena_used(a))
        arena_reset(a)
        print("After Reset:", arena_used(a))
        arena_free(a)
        """
        expected = [
            "Initial Used: 0",
            "After 64: 64",
            "After 128: 192",
            "After Reset: 0"
        ]
        vm_out = self.run_gpx(code)
        self.assertEqual(vm_out, expected)
        native_out = self.compile_and_run_native(code)
        self.assertEqual(native_out.splitlines(), expected)


if __name__ == "__main__":
    unittest.main()
