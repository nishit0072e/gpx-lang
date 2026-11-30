"""
Symbol and Scope management for the GPX programming language.
"""

from typing import Dict, Optional, List, Any
from dataclasses import dataclass


@dataclass
class Type:
    name: str
    size: int = 4
    is_integer: bool = False
    is_float: bool = False
    is_numeric: bool = False

    def __repr__(self) -> str:
        return self.name

    def __eq__(self, other) -> bool:
        if isinstance(other, Type):
            return self.name == other.name
        return False


# Built-in Legacy Primitive Types
BYTE_TYPE = Type("byte", size=1, is_integer=True, is_numeric=True)
SHORT_TYPE = Type("short", size=2, is_integer=True, is_numeric=True)
INT_TYPE = Type("int", size=4, is_integer=True, is_numeric=True)
LONG_TYPE = Type("long", size=8, is_integer=True, is_numeric=True)
CHAR_TYPE = Type("char", size=1, is_integer=True, is_numeric=True)

FLOAT_TYPE = Type("float", size=4, is_float=True, is_numeric=True)
DOUBLE_TYPE = Type("double", size=8, is_float=True, is_numeric=True)

BOOL_TYPE = Type("bool", size=1)
STRING_TYPE = Type("string", size=8)
VOID_TYPE = Type("void", size=0)


def get_type_align(t: Type) -> int:
    if hasattr(t, "alignment") and getattr(t, "alignment") is not None:
        return getattr(t, "alignment")
    if isinstance(t, PointerType):
        return 8
    sz = getattr(t, "size", 4)
    if sz >= 8:
        return 8
    if sz >= 4:
        return 4
    if sz >= 2:
        return 2
    return max(1, sz)


def compute_struct_layout(fields: Dict[str, Type]) -> tuple[int, int]:
    struct_align = 1
    offset = 0
    for f in fields.values():
        f_align = get_type_align(f)
        if f_align > struct_align:
            struct_align = f_align
        if f_align > 0 and (offset % f_align) != 0:
            offset += f_align - (offset % f_align)
        offset += getattr(f, "size", 4)
    if struct_align > 0 and (offset % struct_align) != 0:
        offset += struct_align - (offset % struct_align)
    return max(offset, struct_align), struct_align


def compute_union_layout(fields: Dict[str, Type]) -> tuple[int, int]:
    max_size = max((getattr(f, "size", 4) for f in fields.values()), default=0)
    union_align = max((get_type_align(f) for f in fields.values()), default=1)
    if union_align > 0 and (max_size % union_align) != 0:
        max_size += union_align - (max_size % union_align)
    return max(max_size, union_align), union_align


@dataclass
class StructType(Type):
    fields: Dict[str, Type] = None
    field_visibilities: Dict[str, str] = None
    implements: List[str] = None

    def __init__(self, name: str, fields: Dict[str, Type], field_visibilities: Optional[Dict[str, str]] = None, implements: Optional[List[str]] = None):
        total_size, struct_align = compute_struct_layout(fields)
        super().__init__(name=name, size=total_size)
        self.fields = fields
        self.field_visibilities = field_visibilities or {f: "pub" for f in fields}
        self.implements = implements or []
        self.alignment = struct_align


@dataclass
class InterfaceMethodSig:
    name: str
    param_types: List[Type]
    return_type: Type


@dataclass
class InterfaceType(Type):
    methods: Dict[str, InterfaceMethodSig] = None

    def __init__(self, name: str, methods: Dict[str, InterfaceMethodSig]):
        super().__init__(name=name, size=8)
        self.methods = methods


@dataclass
class UnionType(Type):
    fields: Dict[str, Type] = None

    def __init__(self, name: str, fields: Dict[str, Type]):
        max_size, union_align = compute_union_layout(fields)
        super().__init__(name=name, size=max_size)
        self.fields = fields
        self.alignment = union_align


@dataclass
class EnumType(Type):
    variants: Dict[str, int] = None

    def __init__(self, name: str, variants: Dict[str, int]):
        super().__init__(name=name, size=4, is_integer=True, is_numeric=True)
        self.variants = variants


@dataclass
class PointerType(Type):
    base_type: Type = None

    def __init__(self, base_type: Type):
        super().__init__(name=f"*{base_type.name}", size=8)
        self.base_type = base_type

    def __repr__(self) -> str:
        return f"*{self.base_type}"

    def __eq__(self, other) -> bool:
        if isinstance(other, PointerType):
            return self.base_type == other.base_type
        return False


@dataclass
class ArrayType(Type):
    element_type: Type = None
    count: int = 0

    def __init__(self, element_type: Type, count: int):
        super().__init__(name=f"[{element_type.name}; {count}]", size=element_type.size * count)
        self.element_type = element_type
        self.count = count

    def __repr__(self) -> str:
        return f"[{self.element_type}; {self.count}]"

    def __eq__(self, other) -> bool:
        if isinstance(other, ArrayType):
            return self.element_type == other.element_type and self.count == other.count
        return False


NULL_TYPE = Type("null", size=8)


NUMERIC_RANK: Dict[str, int] = {
    "byte": 1,
    "char": 1,
    "short": 2,
    "int": 3,
    "long": 4,
    "float": 5,
    "double": 6,
}


def can_assign(target: Type, source: Type, literal_val: Optional[Any] = None) -> bool:
    """Determine if a value of type `source` can be assigned to `target`."""
    if getattr(target, "name", "") == "any" or getattr(source, "name", "") == "any":
        return True
    if target == source:
        return True

    # Array assignment rules (must match element type and count)
    if isinstance(target, ArrayType) and isinstance(source, ArrayType):
        return target.element_type == source.element_type and target.count == source.count

    # String assignment rules (can assign null)
    if target == STRING_TYPE and source == NULL_TYPE:
        return True

    # Pointer assignment rules
    if isinstance(target, PointerType):
        if source == NULL_TYPE:
            return True
        if isinstance(source, PointerType):
            if target.base_type == VOID_TYPE or source.base_type == VOID_TYPE:
                return True
            return target.base_type == source.base_type

    # Range check if literal value is provided
    if literal_val is not None:
        if isinstance(literal_val, int) and not isinstance(literal_val, bool):
            if target == BYTE_TYPE:
                return -128 <= literal_val <= 127
            if target == SHORT_TYPE:
                return -32768 <= literal_val <= 32767
            if target == INT_TYPE:
                return -2147483648 <= literal_val <= 2147483647
            if target == LONG_TYPE:
                return -9223372036854775808 <= literal_val <= 9223372036854775807
            if target == CHAR_TYPE:
                return 0 <= literal_val <= 255
            if target in (FLOAT_TYPE, DOUBLE_TYPE):
                return True
        elif isinstance(literal_val, float):
            if target in (FLOAT_TYPE, DOUBLE_TYPE):
                return True
        elif isinstance(literal_val, str) and len(literal_val) == 1:
            if target in (CHAR_TYPE, BYTE_TYPE, SHORT_TYPE, INT_TYPE, LONG_TYPE):
                return True

    # Enum assignment rules
    if isinstance(target, EnumType) and isinstance(source, EnumType):
        return target.name == source.name
    if isinstance(target, EnumType) and source.is_integer:
        return True
    if target.is_integer and isinstance(source, EnumType):
        return True

    # Implicit numeric widening
    if target.is_numeric and source.is_numeric:
        if target.is_integer and source.is_integer:
            if target.name in NUMERIC_RANK and source.name in NUMERIC_RANK:
                return NUMERIC_RANK[target.name] >= NUMERIC_RANK[source.name]
            return False
        if target.is_float and source.is_integer:
            return True
        if target == DOUBLE_TYPE and source == FLOAT_TYPE:
            return True

    return False


def common_numeric_type(t1: Type, t2: Type) -> Optional[Type]:
    """Calculate the common promoted type between two numeric types."""
    if not t1.is_numeric or not t2.is_numeric:
        return None
    rank1 = NUMERIC_RANK[t1.name]
    rank2 = NUMERIC_RANK[t2.name]
    max_rank = max(rank1, rank2)

    # Standard C-style integer promotion: types smaller than int promote to int
    if max_rank < NUMERIC_RANK["int"]:
        return INT_TYPE

    for t in (DOUBLE_TYPE, FLOAT_TYPE, LONG_TYPE, INT_TYPE):
        if NUMERIC_RANK[t.name] == max_rank:
            return t

    return INT_TYPE


@dataclass
class Symbol:
    name: str
    type: Type
    kind: str  # "variable", "parameter", "function", "constant"


@dataclass
class ConstSymbol(Symbol):
    value: Any = None

    def __init__(self, name: str, type: Type, value: Any = None):
        super().__init__(name=name, type=type, kind="constant")
        self.value = value


@dataclass
class FunctionSymbol(Symbol):
    param_types: List[Type]
    return_type: Type

    def __init__(self, name: str, param_types: List[Type], return_type: Type):
        super().__init__(name=name, type=return_type, kind="function")
        self.param_types = param_types
        self.return_type = return_type


class Scope:
    def __init__(self, name: str, parent: Optional["Scope"] = None):
        self.name = name
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> None:
        self.symbols[symbol.name] = symbol

    def resolve(self, name: str) -> Optional[Symbol]:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.resolve(name)
        return None

    def is_local(self, name: str) -> bool:
        return name in self.symbols

    def __repr__(self) -> str:
        return f"Scope({self.name}, symbols={list(self.symbols.keys())})"
