"""
Comprehensive Test Suite for GPX Core OOP Features and Standard Libraries:
1. Encapsulation & Visibility (pub / priv field modifiers)
2. Interfaces & Trait Contracts (interface & implements)
3. Operator Overloading (+, -, *, ==)
4. Standard Library <datetime.gpx>
5. Standard Library <json.gpx>
6. Standard Library <fs.gpx>
"""

import unittest
import os
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer, SemanticError
from compiler.ir import IRGenerator
from compiler.ir_vm import IRVirtualMachine
from compiler.preprocessor import Preprocessor


class TestOOPAndStdlib(unittest.TestCase):
    def run_vm(self, code: str):
        processed = Preprocessor().process(code)
        ast = Parser(Lexer(processed).tokenize()).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        ir = IRGenerator().generate(ast)
        vm = IRVirtualMachine(ir)
        return vm.run()

    def analyze_code(self, code: str):
        processed = Preprocessor().process(code)
        ast = Parser(Lexer(processed).tokenize()).parse()
        sa = SemanticAnalyzer()
        sa.analyze(ast)
        return sa

    # =========================================================================
    # 1. Encapsulation & Visibility (pub / priv)
    # =========================================================================

    def test_pub_priv_allowed_inside_methods(self):
        code = """
        struct Account {
            pub id: int,
            priv balance: int
        }

        fn (self: *Account) deposit(amount: int): int {
            self.balance = self.balance + amount;
            return self.balance;
        }

        fn (self: *Account) get_balance(): int {
            return self.balance;
        }

        fn main(): int {
            let acc: Account;
            acc.id = 101;
            acc.balance = 0; // In method / constructor or direct?
            return acc.id;
        }
        """
        # Testing valid internal method access
        code_valid = """
        struct Account {
            pub id: int,
            priv balance: int
        }

        fn Account_create(id: int, init_bal: int) -> Account {
            let acc: Account;
            acc.id = id;
            acc.balance = init_bal;
            return acc;
        }

        fn (self: *Account) deposit(amount: int): int {
            self.balance = self.balance + amount;
            return self.balance;
        }

        fn (self: *Account) get_balance(): int {
            return self.balance;
        }

        fn main(): int {
            let acc = Account_create(101, 500);
            acc.deposit(250);
            return acc.get_balance();
        }
        """
        ret = self.run_vm(code_valid)
        self.assertEqual(ret, 750)

    def test_priv_field_rejected_from_external_code(self):
        code = """
        struct Vault {
            pub label: string,
            priv secret_code: int
        }

        fn main(): int {
            let v: Vault;
            v.label = "Gold";
            v.secret_code = 1234;
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_code(code)
        self.assertIn("private field", str(ctx.exception).lower())

    def test_priv_member_read_rejected(self):
        code = """
        struct Secret {
            priv key: int
        }

        fn Secret_new(k: int) -> Secret {
            let s: Secret;
            s.key = k;
            return s;
        }

        fn main(): int {
            let s = Secret_new(42);
            let val = s.key;
            return val;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_code(code)
        self.assertIn("private field", str(ctx.exception).lower())

    # =========================================================================
    # 2. Interfaces & Trait Contracts
    # =========================================================================

    def test_interface_implementation_success(self):
        code = """
        interface Describable {
            fn describe(self: *Self) -> int;
        }

        struct Item implements Describable {
            pub id: int
        }

        fn (self: *Item) describe() -> int {
            return self.id * 10;
        }

        fn main(): int {
            let item: Item;
            item.id = 5;
            return item.describe();
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 50)

    def test_interface_missing_method_rejected(self):
        code = """
        interface Greeter {
            fn greet(self: *Self) -> int;
            fn farewell(self: *Self) -> int;
        }

        struct Bot implements Greeter {
            pub name: string
        }

        fn (self: *Bot) greet() -> int {
            return 1;
        }

        fn main(): int {
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_code(code)
        self.assertIn("does not implement required interface method 'farewell'", str(ctx.exception))

    def test_interface_return_type_mismatch_rejected(self):
        code = """
        interface Measurable {
            fn length(self: *Self) -> int;
        }

        struct Ruler implements Measurable {
            pub inches: double
        }

        fn (self: *Ruler) length() -> double {
            return self.inches;
        }

        fn main(): int {
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_code(code)
        self.assertIn("return type", str(ctx.exception).lower())

    def test_interface_param_count_mismatch_rejected(self):
        code = """
        interface Transformer {
            fn transform(self: *Self, factor: int) -> int;
        }

        struct Model implements Transformer {
            pub scale: int
        }

        fn (self: *Model) transform() -> int {
            return self.scale;
        }

        fn main(): int {
            return 0;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.analyze_code(code)
        self.assertIn("parameters", str(ctx.exception).lower())

    # =========================================================================
    # 3. Operator Overloading
    # =========================================================================

    def test_operator_add_overload(self):
        code = """
        struct Vec2 {
            pub x: int,
            pub y: int
        }

        fn (self: Vec2) + (other: Vec2) -> Vec2 {
            let res: Vec2;
            res.x = self.x + other.x;
            res.y = self.y + other.y;
            return res;
        }

        fn main(): int {
            let a: Vec2;
            a.x = 10;
            a.y = 20;

            let b: Vec2;
            b.x = 5;
            b.y = 15;

            let c = a + b;
            return c.x + c.y; // 15 + 35 = 50
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 50)

    def test_operator_eq_overload(self):
        code = """
        struct Complex {
            pub real: int,
            pub imag: int
        }

        fn (self: Complex) == (other: Complex) -> bool {
            if self.real == other.real && self.imag == other.imag {
                return true;
            }
            return false;
        }

        fn main(): int {
            let c1: Complex;
            c1.real = 3;
            c1.imag = 4;

            let c2: Complex;
            c2.real = 3;
            c2.imag = 4;

            let c3: Complex;
            c3.real = 3;
            c3.imag = 5;

            if c1 == c2 && !(c1 == c3) {
                return 100;
            }
            return -1;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 100)

    # =========================================================================
    # 4. Standard Library <datetime.gpx>
    # =========================================================================

    def test_datetime_stdlib(self):
        code = """
        #include <datetime.gpx>

        fn main(): int {
            let dt = DateTime_from_ymd(2024, 2, 29, 12, 30, 0);
            let is_leap = dt.is_leap_year();
            let feb_days = dt.days_in_month();

            if is_leap && feb_days == 29 && dt.year == 2024 && dt.month == 2 {
                return 42;
            }
            return -1;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 42)

    # =========================================================================
    # 5. Standard Library <json.gpx>
    # =========================================================================

    def test_json_stdlib(self):
        code = """
        #include <json.gpx>

        fn main(): int {
            let raw = "{\\"name\\": \\"RISC-V\\", \\"cores\\": 4, \\"active\\": true}";
            let root = json_parse(raw);
            if root == null {
                return 1;
            }

            let name = root.get_string("name");
            let cores = root.get_int("cores");
            let active = root.get_bool("active");

            if cores == 4 && active {
                return 99;
            }
            return 2;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 99)

    # =========================================================================
    # 6. Standard Library <fs.gpx>
    # =========================================================================

    def test_fs_stdlib(self):
        code = """
        #include <fs.gpx>

        fn main(): int {
            let path = "test_unit_fs_temp.txt";
            let w = fs_write_text(path, "Test File Content");
            if w <= 0 {
                return 1;
            }

            if fs_exists(path) == 0 {
                return 2;
            }

            let sz = fs_file_size(path);
            if sz != 17 {
                return 3;
            }

            let f = File_new(path);
            if f.exists() == 0 {
                return 4;
            }

            let r = f.delete();
            if r != 0 {
                return 5;
            }

            if fs_exists(path) != 0 {
                return 6;
            }

            return 0;
        }
        """
        ret = self.run_vm(code)
        self.assertEqual(ret, 0)


if __name__ == "__main__":
    unittest.main()
