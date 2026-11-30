"""
WebAssembly (WASM & WAT) Code Generator Backend for GPX.
Generates standard WebAssembly Text Format (.wat) and pure-Python binary WebAssembly (.wasm).
Fully compliant with the W3C WebAssembly Core Specification.
"""

import struct
import subprocess
import shutil
import tempfile
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional, Any, Union

from compiler.ir import (
    IRModule, IRFunction, IRInstruction,
    Label, LoadConst, Copy, BinOpIR, UnaryOpIR,
    Jump, JumpIfFalse, JumpIfTrue, ParamIR, CallIR, ReturnIR,
    GetFieldIR, SetFieldIR, InitStructIR,
    AddrOfIR, DerefIR, StoreDerefIR, IndirectGetFieldIR, IndirectSetFieldIR,
    InitArrayIR, GetIndexIR, SetIndexIR, AddrOfIndexIR, CastIR
)


# ==============================================================================
# LEB128 Variable-Length Integer Encoding (W3C WASM Standard)
# ==============================================================================

def encode_u32(val: int) -> bytes:
    """Encodes unsigned 32-bit integer as LEB128."""
    val = int(val) & 0xFFFFFFFF
    res = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val == 0:
            res.append(b)
            break
        res.append(b | 0x80)
    return bytes(res)


def encode_i32(val: int) -> bytes:
    """Encodes signed 32-bit integer as LEB128."""
    val = int(val)
    res = bytearray()
    more = True
    while more:
        b = val & 0x7F
        val >>= 7
        if (val == 0 and (b & 0x40) == 0) or (val == -1 and (b & 0x40) != 0):
            more = False
        else:
            b |= 0x80
        res.append(b)
    return bytes(res)


def encode_f64(val: float) -> bytes:
    """Encodes 64-bit IEEE-754 float in little-endian format."""
    return struct.pack("<d", float(val))


def make_section(sec_id: int, content: bytes) -> bytes:
    """Wraps section ID and content with LEB128 length."""
    return bytes([sec_id]) + encode_u32(len(content)) + content


def encode_vector(items: List[bytes]) -> bytes:
    """Encodes a vector: length count + concatenated item bytes."""
    return encode_u32(len(items)) + b"".join(items)


def encode_name(s: str) -> bytes:
    """Encodes a UTF-8 string: length + utf-8 bytes."""
    raw = s.encode("utf-8")
    return encode_u32(len(raw)) + raw


# WASM Type Constants
VALTYPE_I32 = 0x7F
VALTYPE_I64 = 0x7E
VALTYPE_F32 = 0x7D
VALTYPE_F64 = 0x7C
BLOCK_VOID  = 0x40


class BasicBlock:
    def __init__(self, block_id: int, label: Optional[str] = None):
        self.block_id = block_id
        self.label = label
        self.instructions: List[IRInstruction] = []


class WASMCodeGen:
    def __init__(self):
        self.string_pool: Dict[str, int] = {}
        self.string_vars: Set[str] = set()
        self.data_bytes = bytearray()
        self.heap_start = 1024
        self.struct_field_offsets: Dict[str, Dict[str, int]] = {}
        self.struct_sizes: Dict[str, int] = {}
        self.all_field_offsets: Dict[str, int] = {}

    def _allocate_string(self, s: str) -> int:
        if s in self.string_pool:
            return self.string_pool[s]
        offset = 64 + len(self.data_bytes)
        raw = s.encode("utf-8") + b"\x00"
        self.data_bytes.extend(raw)
        self.string_pool[s] = offset
        return offset

    def _compute_struct_layouts(self, module: IRModule):
        self.struct_field_offsets = {}
        self.struct_sizes = {}
        self.all_field_offsets = {}

        if not module.structs:
            return

        for s in module.structs:
            offset = 0
            self.struct_field_offsets[s.name] = {}
            for f in s.fields:
                self.struct_field_offsets[s.name][f.name] = offset
                self.all_field_offsets[f.name] = offset
                is_f64 = getattr(f, "type_name", "") in ("float", "double")
                offset += 8 if is_f64 else 4
            self.struct_sizes[s.name] = max(offset, 4)

    # --------------------------------------------------------------------------
    # 1. WebAssembly Text Format (.wat) Generation
    # --------------------------------------------------------------------------

    def generate(self, module: IRModule) -> str:
        """Alias for generate_wat to conform to backend code generator interface."""
        return self.generate_wat(module)

    def generate_wat(self, module: IRModule) -> str:
        """Generates human-readable, publication-quality WebAssembly Text (WAT)."""
        self._compute_struct_layouts(module)
        lines: List[str] = [
            ";; ============================================================================",
            ";; GPX WebAssembly (WASM/WAT) Target Output",
            ";; Target-Agnostic Three-Address Code -> Standard WebAssembly S-Expressions",
            ";; ============================================================================",
            "(module",
            "  ;; Host Environment Imports",
            '  (import "env" "print_i32" (func $print_i32 (param i32)))',
            '  (import "env" "print_f64" (func $print_f64 (param f64)))',
            '  (import "env" "print_str" (func $print_str (param i32)))',
            '  (import "env" "print_char" (func $print_char (param i32)))',
            '  (import "env" "print" (func $print (param i32)))',
            "",
            "  ;; Linear Memory (1 Page = 64KB, Growable)",
            '  (memory (export "memory") 1)',
            "",
            "  ;; Heap Base Pointer for Dynamic Allocations",
            "  (global $__heap_ptr (mut i32) (i32.const 1024))",
            "",
            "  ;; Dynamic Heap Allocator ($malloc)",
            "  (func $malloc (param $size i32) (result i32)",
            "    (local $old_ptr i32)",
            "    (local.set $old_ptr (global.get $__heap_ptr))",
            "    (global.set $__heap_ptr",
            "      (i32.and (i32.add (i32.add (local.get $old_ptr) (local.get $size)) (i32.const 7)) (i32.const -8))",
            "    )",
            "    (local.get $old_ptr)",
            "  )",
            "",
            "  ;; Memory Deallocator ($free)",
            "  (func $free (param $ptr i32)",
            "    ;; No-op in bump allocator",
            "  )",
            "",
        ]

        for func in module.functions:
            lines.extend(self._generate_wat_function(func))
            lines.append("")

        # Add Data Segment if any strings allocated
        if self.data_bytes:
            escaped = "".join(f"\\{b:02x}" if b < 32 or b > 126 or b == 34 or b == 92 else chr(b) for b in self.data_bytes)
            lines.append(f'  (data (i32.const 64) "{escaped}")')

        lines.append(")")
        return "\n".join(lines)

    def _generate_wat_function(self, func: IRFunction) -> List[str]:
        float_vars: Set[str] = set()
        for instr in func.instructions:
            if isinstance(instr, LoadConst) and isinstance(instr.value, float):
                float_vars.add(instr.dest)
            elif isinstance(instr, CastIR) and instr.target_type in ("float", "double"):
                float_vars.add(instr.dest)

        param_strs = [f"(param ${p} {'f64' if p in float_vars else 'i32'})" for p in func.params]
        is_main = (func.name == "main")
        export_str = ' (export "main")' if is_main else f' (export "{func.name}")'
        ret_type = "result i32"

        lines = [
            f"  ;; --- Function: {func.name} ---",
            f"  (func ${func.name}{export_str} {' '.join(param_strs)} ({ret_type})",
        ]

        locals_set: Set[str] = set()
        for instr in func.instructions:
            dest = getattr(instr, "dest", None)
            if dest and dest not in func.params:
                locals_set.add(dest)
            for attr in ("src", "left", "right", "condition", "arg", "value", "pointer", "object", "array", "index", "ptr"):
                val = getattr(instr, attr, None)
                if val and isinstance(val, str) and not val.startswith(".") and val not in func.params:
                    locals_set.add(val)

        for loc in sorted(list(locals_set)):
            v_type = "f64" if loc in float_vars else "i32"
            lines.append(f"    (local ${loc} {v_type})")

        lines.append("    (local $__state i32)")

        blocks, label_map = self._build_basic_blocks(func.instructions)
        num_blocks = len(blocks)

        if num_blocks <= 1:
            call_args: List[str] = []
            if blocks:
                for instr in blocks[0].instructions:
                    lines.extend(self._emit_wat_instr(instr, call_args, float_vars))
            lines.append("    (i32.const 0)")
            lines.append("    (return)")
            lines.append("  )")
            return lines

        lines.append("    (local.set $__state (i32.const 0))")
        lines.append("    (loop $dispatch_loop")
        lines.append("      (block $b_exit")

        for b_id in reversed(range(num_blocks)):
            lines.append(f"        {'  ' * (num_blocks - b_id)}(block $b_{b_id}")

        target_labels = " ".join(f"$b_{i}" for i in range(num_blocks))
        indent = "  " * (num_blocks + 1)
        lines.append(f"          {indent}(br_table {target_labels} $b_exit (local.get $__state))")
        lines.append(f"        {indent}) ;; end $b_0")

        for b_idx, bb in enumerate(blocks):
            b_indent = "  " * (num_blocks - b_idx)
            lines.append(f"        {b_indent};; [Block {bb.block_id} - Label: {bb.label}]")
            call_args = []
            for instr in bb.instructions:
                if isinstance(instr, Label):
                    continue
                elif isinstance(instr, Jump):
                    target_id = label_map.get(instr.target, 0)
                    lines.append(f"        {b_indent}(local.set $__state (i32.const {target_id}))")
                    lines.append(f"        {b_indent}(br $dispatch_loop)")
                elif isinstance(instr, JumpIfFalse):
                    target_id = label_map.get(instr.target, 0)
                    next_id = b_idx + 1 if (b_idx + 1 < num_blocks) else 0
                    lines.append(f"        {b_indent}(if (i32.eqz (local.get ${instr.condition}))")
                    lines.append(f"        {b_indent}  (then (local.set $__state (i32.const {target_id})) (br $dispatch_loop))")
                    lines.append(f"        {b_indent}  (else (local.set $__state (i32.const {next_id})) (br $dispatch_loop))")
                    lines.append(f"        {b_indent})")
                else:
                    lines.extend(self._emit_wat_instr(instr, call_args, float_vars, b_indent))

            if b_idx + 1 < num_blocks and not self._is_block_terminated(bb):
                lines.append(f"        {b_indent}(local.set $__state (i32.const {b_idx + 1}))")
                lines.append(f"        {b_indent}(br $dispatch_loop)")

            lines.append(f"      {b_indent}) ;; end $b_{b_idx + 1}")

        lines.append("    ) ;; end $b_exit")
        lines.append("    ) ;; end $dispatch_loop")
        lines.append("    (i32.const 0)")
        lines.append("  )")
        return lines

    def _emit_wat_instr(self, instr: IRInstruction, call_args: List[str], float_vars: Set[str], indent: str = "    ") -> List[str]:
        lines: List[str] = []
        if isinstance(instr, LoadConst):
            val = instr.value
            if isinstance(val, bool):
                lines.append(f"{indent}(local.set ${instr.dest} (i32.const {1 if val else 0}))")
            elif isinstance(val, int):
                lines.append(f"{indent}(local.set ${instr.dest} (i32.const {val}))")
            elif isinstance(val, float):
                lines.append(f"{indent}(local.set ${instr.dest} (f64.const {val}))")
            elif isinstance(val, str):
                str_off = self._allocate_string(val)
                self.string_vars.add(instr.dest)
                lines.append(f"{indent}(local.set ${instr.dest} (i32.const {str_off}))")

        elif isinstance(instr, Copy):
            if instr.src in self.string_vars:
                self.string_vars.add(instr.dest)
            lines.append(f"{indent}(local.set ${instr.dest} (local.get ${instr.src}))")

        elif isinstance(instr, AddrOfIR):
            lines.append(f"{indent}(local.set ${instr.dest} (local.get ${instr.src}))")

        elif isinstance(instr, InitStructIR):
            sz = self.struct_sizes.get(instr.struct_name, 16)
            lines.append(f"{indent}(local.set ${instr.dest} (call $malloc (i32.const {sz})))")

        elif isinstance(instr, GetFieldIR):
            off = self.all_field_offsets.get(instr.field, 0)
            lines.append(f"{indent}(local.set ${instr.dest} (i32.load offset={off} (local.get ${instr.object})))")

        elif isinstance(instr, SetFieldIR):
            off = self.all_field_offsets.get(instr.field, 0)
            lines.append(f"{indent}(i32.store offset={off} (local.get ${instr.object}) (local.get ${instr.src}))")

        elif isinstance(instr, IndirectGetFieldIR):
            off = self.all_field_offsets.get(instr.field, 0)
            lines.append(f"{indent}(local.set ${instr.dest} (i32.load offset={off} (local.get ${instr.ptr})))")

        elif isinstance(instr, IndirectSetFieldIR):
            off = self.all_field_offsets.get(instr.field, 0)
            lines.append(f"{indent}(i32.store offset={off} (local.get ${instr.ptr}) (local.get ${instr.src}))")

        elif isinstance(instr, BinOpIR):
            is_float = (instr.dest in float_vars or instr.left in float_vars or instr.right in float_vars)
            wat_op = self._map_wat_binop(instr.op, is_float)
            lines.append(f"{indent}(local.set ${instr.dest} ({wat_op} (local.get ${instr.left}) (local.get ${instr.right})))")

        elif isinstance(instr, UnaryOpIR):
            if instr.op == "-":
                if instr.dest in float_vars or instr.src in float_vars:
                    lines.append(f"{indent}(local.set ${instr.dest} (f64.neg (local.get ${instr.src})))")
                else:
                    lines.append(f"{indent}(local.set ${instr.dest} (i32.sub (i32.const 0) (local.get ${instr.src})))")
            elif instr.op == "!":
                lines.append(f"{indent}(local.set ${instr.dest} (i32.eqz (local.get ${instr.src})))")

        elif isinstance(instr, ParamIR):
            call_args.append(instr.arg)

        elif isinstance(instr, CallIR):
            passed = call_args[-instr.num_args:] if instr.num_args > 0 else []
            if instr.num_args > 0:
                del call_args[-instr.num_args:]
            if instr.callee in ("print", "println"):
                arg_name = passed[0] if passed else ""
                if arg_name in float_vars:
                    lines.append(f"{indent}(call $print_f64 (local.get ${arg_name}))")
                elif arg_name in self.string_vars:
                    lines.append(f"{indent}(call $print_str (local.get ${arg_name}))")
                else:
                    lines.append(f"{indent}(call $print_i32 (local.get ${arg_name}))")
            else:
                args_str = " ".join(f"(local.get ${a})" for a in passed)
                if instr.dest:
                    lines.append(f"{indent}(local.set ${instr.dest} (call ${instr.callee} {args_str}))")
                else:
                    lines.append(f"{indent}(call ${instr.callee} {args_str})")

        elif isinstance(instr, ReturnIR):
            if instr.value:
                if instr.value in float_vars:
                    lines.append(f"{indent}(return (i32.trunc_f64_s (local.get ${instr.value})))")
                else:
                    lines.append(f"{indent}(return (local.get ${instr.value}))")
            else:
                lines.append(f"{indent}(return (i32.const 0))")

        elif isinstance(instr, DerefIR):
            lines.append(f"{indent}(local.set ${instr.dest} (i32.load (local.get ${instr.pointer})))")

        elif isinstance(instr, StoreDerefIR):
            lines.append(f"{indent}(i32.store (local.get ${instr.pointer}) (local.get ${instr.value}))")

        return lines

    def _map_wat_binop(self, op: str, is_float: bool) -> str:
        if is_float:
            return {
                "+": "f64.add", "-": "f64.sub", "*": "f64.mul", "/": "f64.div",
                "==": "f64.eq", "!=": "f64.ne", "<": "f64.lt", "<=": "f64.le",
                ">": "f64.gt", ">=": "f64.ge"
            }.get(op, "f64.add")
        return {
            "+": "i32.add", "-": "i32.sub", "*": "i32.mul", "/": "i32.div_s", "%": "i32.rem_s",
            "==": "i32.eq", "!=": "i32.ne", "<": "i32.lt_s", "<=": "i32.le_s",
            ">": "i32.gt_s", ">=": "i32.ge_s", "&&": "i32.and", "||": "i32.or",
            "&": "i32.and", "|": "i32.or", "^": "i32.xor", "<<": "i32.shl", ">>": "i32.shr_s"
        }.get(op, "i32.add")

    def _build_basic_blocks(self, instructions: List[IRInstruction]) -> Tuple[List[BasicBlock], Dict[str, int]]:
        blocks: List[BasicBlock] = []
        label_map: Dict[str, int] = {}

        current_block = BasicBlock(0, label="entry")
        blocks.append(current_block)

        for instr in instructions:
            if isinstance(instr, Label):
                if current_block.instructions:
                    current_block = BasicBlock(len(blocks), label=instr.name)
                    blocks.append(current_block)
                else:
                    current_block.label = instr.name
                label_map[instr.name] = current_block.block_id
                current_block.instructions.append(instr)
            else:
                current_block.instructions.append(instr)
                if isinstance(instr, (Jump, JumpIfFalse, JumpIfTrue, ReturnIR)):
                    current_block = BasicBlock(len(blocks))
                    blocks.append(current_block)

        blocks = [b for b in blocks if b.instructions or b.block_id == 0]
        for idx, b in enumerate(blocks):
            b.block_id = idx
            if b.label:
                label_map[b.label] = idx

        return blocks, label_map

    def _is_block_terminated(self, bb: BasicBlock) -> bool:
        if not bb.instructions:
            return False
        return isinstance(bb.instructions[-1], (Jump, ReturnIR))

    # --------------------------------------------------------------------------
    # 2. Pure-Python WebAssembly Binary (.wasm) Encoding
    # --------------------------------------------------------------------------

    def generate_wasm(self, module: IRModule) -> bytes:
        """Encodes complete binary WebAssembly (.wasm) with zero external toolchain dependencies."""
        self._compute_struct_layouts(module)
        magic = b"\x00asm\x01\x00\x00\x00"

        # 1. Type Section (1)
        # Type 0: (i32) -> void [print_i32, print, free]
        # Type 1: (f64) -> void [print_f64]
        # Type 2: (i32) -> void [print_str]
        # Type 3: (i32) -> i32  [malloc]
        type_entries: List[bytes] = [
            b"\x60" + encode_vector([bytes([VALTYPE_I32])]) + encode_vector([]),
            b"\x60" + encode_vector([bytes([VALTYPE_F64])]) + encode_vector([]),
            b"\x60" + encode_vector([bytes([VALTYPE_I32])]) + encode_vector([]),
            b"\x60" + encode_vector([bytes([VALTYPE_I32])]) + encode_vector([bytes([VALTYPE_I32])]),
        ]

        func_sig_map: Dict[str, int] = {}
        for func in module.functions:
            param_types = [bytes([VALTYPE_I32]) for _ in func.params]
            res_types = [bytes([VALTYPE_I32])]
            sig = b"\x60" + encode_vector(param_types) + encode_vector(res_types)
            sig_idx = len(type_entries)
            type_entries.append(sig)
            func_sig_map[func.name] = sig_idx

        sec_type = make_section(1, encode_vector(type_entries))

        # 2. Import Section (2)
        import_entries = [
            encode_name("env") + encode_name("print_i32") + b"\x00" + encode_u32(0),
            encode_name("env") + encode_name("print_f64") + b"\x00" + encode_u32(1),
            encode_name("env") + encode_name("print_str") + b"\x00" + encode_u32(2),
            encode_name("env") + encode_name("print")     + b"\x00" + encode_u32(0),
        ]
        sec_import = make_section(2, encode_vector(import_entries))
        num_imports = len(import_entries)

        # 3. Function Section (3)
        defined_func_types: List[bytes] = [encode_u32(3)]  # malloc is type 3
        for func in module.functions:
            defined_func_types.append(encode_u32(func_sig_map[func.name]))
        sec_func = make_section(3, encode_vector(defined_func_types))

        user_func_indices: Dict[str, int] = {}
        curr_idx = num_imports + 1  # after imports + malloc
        for func in module.functions:
            user_func_indices[func.name] = curr_idx
            curr_idx += 1

        # 4. Memory Section (5)
        sec_memory = make_section(5, encode_vector([b"\x00" + encode_u32(1)]))

        # 5. Global Section (6)
        heap_global = bytes([VALTYPE_I32, 0x01, 0x41]) + encode_i32(1024) + b"\x0b"
        sec_global = make_section(6, encode_vector([heap_global]))

        # 6. Export Section (7)
        export_entries = [
            encode_name("memory") + b"\x02\x00",
            encode_name("malloc") + b"\x00" + encode_u32(num_imports),
        ]
        for func in module.functions:
            export_entries.append(
                encode_name(func.name) + b"\x00" + encode_u32(user_func_indices[func.name])
            )
        sec_export = make_section(7, encode_vector(export_entries))

        # 7. Code Section (10)
        code_entries: List[bytes] = []

        # Body for $malloc(size: i32) -> i32
        malloc_body = bytearray()
        malloc_body += encode_vector([encode_u32(1) + bytes([VALTYPE_I32])])  # 1 local: old_ptr
        malloc_body += b"\x23\x00\x21\x01"
        malloc_body += b"\x20\x01\x20\x00\x6a\x41\x07\x6a\x41" + encode_i32(-8) + b"\x71\x24\x00"
        malloc_body += b"\x20\x01\x0b"
        code_entries.append(encode_u32(len(malloc_body)) + bytes(malloc_body))

        # Bodies for user functions
        for func in module.functions:
            func_bytes = self._encode_binary_function(func, user_func_indices)
            code_entries.append(encode_u32(len(func_bytes)) + func_bytes)

        sec_code = make_section(10, encode_vector(code_entries))

        # 8. Data Section (11)
        sec_data = b""
        if self.data_bytes:
            seg = b"\x00\x41" + encode_i32(64) + b"\x0b" + encode_u32(len(self.data_bytes)) + bytes(self.data_bytes)
            sec_data = make_section(11, encode_vector([seg]))

        return magic + sec_type + sec_import + sec_func + sec_memory + sec_global + sec_export + sec_code + sec_data

    def _encode_binary_function(self, func: IRFunction, func_index_map: Dict[str, int]) -> bytes:
        var_map: Dict[str, int] = {}
        for idx, p in enumerate(func.params):
            var_map[p] = idx

        state_idx = len(func.params)
        curr_loc_idx = state_idx + 1
        for instr in func.instructions:
            dest = getattr(instr, "dest", None)
            if dest and dest not in var_map:
                var_map[dest] = curr_loc_idx
                curr_loc_idx += 1
            for attr in ("src", "left", "right", "condition", "arg", "value", "pointer", "object", "array", "index", "ptr"):
                val = getattr(instr, attr, None)
                if val and isinstance(val, str) and not val.startswith(".") and val not in var_map:
                    var_map[val] = curr_loc_idx
                    curr_loc_idx += 1

        total_locals = curr_loc_idx - len(func.params)
        body = bytearray()
        body += encode_vector([encode_u32(total_locals) + bytes([VALTYPE_I32])])

        blocks, label_map = self._build_basic_blocks(func.instructions)
        num_blocks = len(blocks)

        def emit_instr(instr: IRInstruction, call_args: List[str], b_idx: int):
            nonlocal body
            if isinstance(instr, Label):
                pass

            elif isinstance(instr, LoadConst):
                val = instr.value
                if isinstance(val, bool):
                    body += bytes([0x41]) + encode_i32(1 if val else 0)
                elif isinstance(val, int):
                    body += bytes([0x41]) + encode_i32(val)
                elif isinstance(val, float):
                    body += bytes([0x41]) + encode_i32(int(val))
                elif isinstance(val, str):
                    self.string_vars.add(instr.dest)
                    str_off = self._allocate_string(val)
                    body += bytes([0x41]) + encode_i32(str_off)
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, Copy):
                body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, AddrOfIR):
                body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, InitStructIR):
                sz = self.struct_sizes.get(instr.struct_name, 16)
                body += bytes([0x41]) + encode_i32(sz)
                body += bytes([0x10, 0x04])  # call malloc (index 4)
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, GetFieldIR):
                off = self.all_field_offsets.get(instr.field, 0)
                body += bytes([0x20]) + encode_u32(var_map.get(instr.object, 0))
                body += bytes([0x28, 0x02]) + encode_u32(off)
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, SetFieldIR):
                off = self.all_field_offsets.get(instr.field, 0)
                body += bytes([0x20]) + encode_u32(var_map.get(instr.object, 0))
                body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                body += bytes([0x36, 0x02]) + encode_u32(off)

            elif isinstance(instr, IndirectGetFieldIR):
                off = self.all_field_offsets.get(instr.field, 0)
                body += bytes([0x20]) + encode_u32(var_map.get(instr.ptr, 0))
                body += bytes([0x28, 0x02]) + encode_u32(off)
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, IndirectSetFieldIR):
                off = self.all_field_offsets.get(instr.field, 0)
                body += bytes([0x20]) + encode_u32(var_map.get(instr.ptr, 0))
                body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                body += bytes([0x36, 0x02]) + encode_u32(off)

            elif isinstance(instr, BinOpIR):
                body += bytes([0x20]) + encode_u32(var_map.get(instr.left, 0))
                body += bytes([0x20]) + encode_u32(var_map.get(instr.right, 0))
                opcode = self._map_wasm_binop(instr.op)
                body += bytes([opcode])
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, UnaryOpIR):
                if instr.op == "-":
                    body += bytes([0x41, 0x00])
                    body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                    body += bytes([0x6B])
                elif instr.op == "!":
                    body += bytes([0x20]) + encode_u32(var_map.get(instr.src, 0))
                    body += bytes([0x45])
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, Jump):
                target_id = label_map.get(instr.target, 0)
                body += bytes([0x41]) + encode_i32(target_id)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx)

            elif isinstance(instr, JumpIfFalse):
                target_id = label_map.get(instr.target, 0)
                next_id = b_idx + 1 if (b_idx + 1 < num_blocks) else 0
                body += bytes([0x20]) + encode_u32(var_map.get(instr.condition, 0))
                body += bytes([0x45, 0x04, BLOCK_VOID])
                body += bytes([0x41]) + encode_i32(target_id)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx + 1)
                body += bytes([0x05])
                body += bytes([0x41]) + encode_i32(next_id)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx + 1)
                body += bytes([0x0B])

            elif isinstance(instr, JumpIfTrue):
                target_id = label_map.get(instr.target, 0)
                next_id = b_idx + 1 if (b_idx + 1 < num_blocks) else 0
                body += bytes([0x20]) + encode_u32(var_map.get(instr.condition, 0))
                body += bytes([0x04, BLOCK_VOID])
                body += bytes([0x41]) + encode_i32(target_id)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx + 1)
                body += bytes([0x05])
                body += bytes([0x41]) + encode_i32(next_id)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx + 1)
                body += bytes([0x0B])

            elif isinstance(instr, ParamIR):
                call_args.append(instr.arg)

            elif isinstance(instr, CallIR):
                passed = call_args[-instr.num_args:] if instr.num_args > 0 else []
                if instr.num_args > 0:
                    del call_args[-instr.num_args:]
                for a in passed:
                    body += bytes([0x20]) + encode_u32(var_map.get(a, 0))
                if instr.callee in ("print", "println"):
                    arg_is_str = passed and (passed[0] in self.string_vars)
                    body += bytes([0x10, 0x02 if arg_is_str else 0x00])  # print_str (2) or print_i32 (0)
                else:
                    f_idx = func_index_map.get(instr.callee, 0)
                    body += bytes([0x10]) + encode_u32(f_idx)
                    if instr.dest:
                        body += bytes([0x21]) + encode_u32(var_map[instr.dest])
                    else:
                        body += bytes([0x1A])

            elif isinstance(instr, ReturnIR):
                if instr.value:
                    body += bytes([0x20]) + encode_u32(var_map.get(instr.value, 0))
                else:
                    body += bytes([0x41, 0x00])
                body += bytes([0x0F])

            elif isinstance(instr, DerefIR):
                body += bytes([0x20]) + encode_u32(var_map.get(instr.pointer, 0))
                body += bytes([0x28, 0x02, 0x00])
                body += bytes([0x21]) + encode_u32(var_map[instr.dest])

            elif isinstance(instr, StoreDerefIR):
                body += bytes([0x20]) + encode_u32(var_map.get(instr.pointer, 0))
                body += bytes([0x20]) + encode_u32(var_map.get(instr.value, 0))
                body += bytes([0x36, 0x02, 0x00])

        if num_blocks <= 1:
            call_args: List[str] = []
            if blocks:
                for instr in blocks[0].instructions:
                    emit_instr(instr, call_args, 0)
            body += bytes([0x41, 0x00, 0x0F])
            body += b"\x0b"
            return bytes(body)

        body += b"\x41\x00" + bytes([0x21]) + encode_u32(state_idx)
        body += bytes([0x03, BLOCK_VOID])  # loop
        body += bytes([0x02, BLOCK_VOID])  # block exit
        for _ in range(num_blocks):
            body += bytes([0x02, BLOCK_VOID])

        body += bytes([0x20]) + encode_u32(state_idx)
        body += bytes([0x0E]) + encode_u32(num_blocks)
        for i in range(num_blocks):
            body += encode_u32(i)
        body += encode_u32(num_blocks)
        body += b"\x0b"  # end b0

        for b_idx, bb in enumerate(blocks):
            call_args = []
            for instr in bb.instructions:
                emit_instr(instr, call_args, b_idx)
            if b_idx + 1 < num_blocks and not self._is_block_terminated(bb):
                body += bytes([0x41]) + encode_i32(b_idx + 1)
                body += bytes([0x21]) + encode_u32(state_idx)
                body += bytes([0x0C]) + encode_u32(num_blocks - b_idx)
            body += b"\x0b"

        body += b"\x0b"  # end loop
        body += bytes([0x41, 0x00, 0x0F])
        body += b"\x0b"
        return bytes(body)

    def _map_wasm_binop(self, op: str) -> int:
        return {
            "+": 0x6A, "-": 0x6B, "*": 0x6C, "/": 0x6D, "%": 0x6F,
            "==": 0x46, "!=": 0x47, "<": 0x48, "<=": 0x4C, ">": 0x4A, ">=": 0x4E,
            "&&": 0x71, "||": 0x72, "&": 0x71, "|": 0x72, "^": 0x73, "<<": 0x74, ">>": 0x75
        }.get(op, 0x6A)

    # --------------------------------------------------------------------------
    # 3. Node.js & Browser Execution Harness
    # --------------------------------------------------------------------------

    def run_node(self, wasm_bytes: bytes, entry_point: str = "main") -> Tuple[int, str]:
        """Runs the compiled WASM binary using Node.js and returns (exit_code, stdout)."""
        node_exe = shutil.which("node") or (r"C:\Program Files\nodejs\node.exe" if Path(r"C:\Program Files\nodejs\node.exe").exists() else "node")
        with tempfile.TemporaryDirectory() as tmp_dir:
            wasm_path = Path(tmp_dir) / "app.wasm"
            wasm_path.write_bytes(wasm_bytes)

            runner_js = f"""
            const fs = require('fs');
            const bytes = fs.readFileSync({repr(str(wasm_path))});

            let memoryInstance = null;

            const importObject = {{
                env: {{
                    print_i32: (val) => {{
                        console.log(val);
                    }},
                    print_f64: (val) => {{
                        console.log(val);
                    }},
                    print: (val) => {{
                        console.log(val);
                    }},
                    print_char: (ch) => {{
                        process.stdout.write(String.fromCharCode(ch));
                    }},
                    print_str: (ptr) => {{
                        if (!memoryInstance) return;
                        const mem = new Uint8Array(memoryInstance.buffer);
                        let s = "";
                        let p = ptr;
                        while (mem[p] !== 0 && p < mem.length) {{
                            s += String.fromCharCode(mem[p]);
                            p++;
                        }}
                        console.log(s);
                    }}
                }}
            }};

            try {{
                const mod = new WebAssembly.Module(bytes);
                const instance = new WebAssembly.Instance(mod, importObject);
                memoryInstance = instance.exports.memory;

                if (typeof instance.exports.{entry_point} === 'function') {{
                    const ret = instance.exports.{entry_point}();
                    process.exit(ret !== undefined ? ret : 0);
                }} else {{
                    console.error("Entry point '{entry_point}' not found in WASM exports.");
                    process.exit(1);
                }}
            }} catch (err) {{
                console.error("WASM Execution Error: " + err);
                process.exit(1);
            }}
            """
            js_path = Path(tmp_dir) / "runner.js"
            js_path.write_text(runner_js, encoding="utf-8")

            res = subprocess.run([node_exe, str(js_path)], capture_output=True, text=True)
            return res.returncode, res.stdout + res.stderr
