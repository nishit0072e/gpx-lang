"""
C99 Transpilation Code Generator Backend for GPX.
Emits standard, portable ANSI C code that can be compiled with gcc, clang, or MSVC.
"""

import subprocess
from typing import List, Set, Dict, Any, Optional
from pathlib import Path
from compiler.ir import (
    IRModule, IRFunction, IRInstruction,
    Label, LoadConst, Copy, BinOpIR, UnaryOpIR,
    Jump, JumpIfFalse, JumpIfTrue, ParamIR, CallIR, ReturnIR,
    GetFieldIR, SetFieldIR, InitStructIR,
    AddrOfIR, DerefIR, StoreDerefIR, IndirectGetFieldIR, IndirectSetFieldIR,
    InitArrayIR, GetIndexIR, SetIndexIR, AddrOfIndexIR, CastIR
)


def _escape_c_string(s: str) -> str:
    res = []
    for ch in s:
        if ch == '\\':
            res.append('\\\\')
        elif ch == '"':
            res.append('\\"')
        elif ch == '\n':
            res.append('\\n')
        elif ch == '\t':
            res.append('\\t')
        elif ch == '\r':
            res.append('\\r')
        elif ch == '\a':
            res.append('\\a')
        elif ch == '\b':
            res.append('\\b')
        elif ch == '\f':
            res.append('\\f')
        elif ch == '\v':
            res.append('\\v')
        elif ch == '\0':
            res.append('\\0')
        elif 32 <= ord(ch) <= 126:
            res.append(ch)
        else:
            res.append(f'\\x{ord(ch):02x}')
    return "".join(res)


def _escape_c_char(ch: str) -> str:
    if ch == '\\':
        return "\\\\"
    elif ch == "'":
        return "\\'"
    elif ch == '\n':
        return "\\n"
    elif ch == '\t':
        return "\\t"
    elif ch == '\r':
        return "\\r"
    elif ch == '\a':
        return "\\a"
    elif ch == '\b':
        return "\\b"
    elif ch == '\f':
        return "\\f"
    elif ch == '\v':
        return "\\v"
    elif ch == '\0':
        return "\\0"
    elif 32 <= ord(ch) <= 126:
        return ch
    else:
        return f"\\x{ord(ch):02x}"


def _gpx_to_c_type(type_name: Optional[str], custom_types: Optional[Set[str]] = None) -> str:
    if not type_name:
        return "int64_t"
    if type_name == "null":
        return "void*"
    if type_name.startswith("*"):
        base_c = _gpx_to_c_type(type_name[1:], custom_types)
        return f"{base_c}*"
    if type_name.startswith("[") and type_name.endswith("]"):
        inner = type_name[1:-1].strip()
        if ";" in inner:
            elem_part, _ = inner.split(";", 1)
            return _gpx_to_c_type(elem_part.strip(), custom_types)
    if custom_types and type_name in custom_types:
        return type_name
    if type_name == "int":
        return "int32_t"
    elif type_name == "long":
        return "int64_t"
    elif type_name == "short":
        return "int16_t"
    elif type_name == "byte":
        return "int8_t"
    elif type_name in ("float", "double"):
        return "double"
    elif type_name == "string":
        return "const char*"
    elif type_name == "char":
        return "char"
    elif type_name == "bool":
        return "bool"
    elif type_name == "void":
        return "void"
    return type_name if (custom_types and type_name in custom_types) else "int64_t"


BUILTIN_SIGS: Dict[str, tuple[List[str], str]] = {
    "strlen": (["string"], "int"),
    "str_len": (["string"], "int"),
    "str_concat": (["string", "string"], "string"),
    "substr": (["string", "int", "int"], "string"),
    "str_char_at": (["string", "int"], "char"),
    "str_contains": (["string", "string"], "bool"),
    "str_starts_with": (["string", "string"], "bool"),
    "str_ends_with": (["string", "string"], "bool"),
    "str_index_of": (["string", "string"], "int"),
    "int_to_str": (["int"], "string"),
    "str_from_int": (["int"], "string"),
    "str_to_int": (["string"], "int"),
    "str_to_upper": (["string"], "string"),
    "str_to_lower": (["string"], "string"),
    "str_trim": (["string"], "string"),
    "str_cmp": (["string", "string"], "int"),
    "char_to_str": (["char"], "string"),
    "str_repeat": (["string", "int"], "string"),
    "str_replace": (["string", "string", "string"], "string"),
    "print": (["any"], "void"),
    "printf": (["string"], "void"),
    "malloc": (["int"], "*void"),
    "calloc": (["int", "int"], "*void"),
    "realloc": (["*void", "int"], "*void"),
    "free": (["*void"], "void"),
    "memcpy": (["*void", "*void", "int"], "*void"),
    "memset": (["*void", "int", "int"], "*void"),
    "memcmp": (["*void", "*void", "int"], "int"),
    "fopen": (["string", "string"], "*void"),
    "fclose": (["*void"], "int"),
    "fread": (["*void", "int", "int", "*void"], "int"),
    "fwrite": (["*void", "int", "int", "*void"], "int"),
    "fseek": (["*void", "int", "int"], "int"),
    "ftell": (["*void"], "int"),
    "feof": (["*void"], "int"),
    "fflush": (["*void"], "int"),
    "read_file": (["string"], "string"),
    "write_file": (["string", "string"], "int"),
    "append_file": (["string", "string"], "int"),
    "file_exists": (["string"], "int"),
    "file_remove": (["string"], "int"),
    "sqrt": (["double"], "double"),
    "pow": (["double", "double"], "double"),
    "abs": (["int"], "int"),
    "fabs": (["double"], "double"),
    "floor": (["double"], "double"),
    "ceil": (["double"], "double"),
    "round": (["double"], "double"),
    "sin": (["double"], "double"),
    "cos": (["double"], "double"),
    "tan": (["double"], "double"),
    "log": (["double"], "double"),
    "exp": (["double"], "double"),
    "min": (["double", "double"], "double"),
    "max": (["double", "double"], "double"),
    "time_now_ms": ([], "int"),
    "time_now_sec": ([], "int"),
    "sleep_ms": (["int"], "int"),
    "env_get": (["string"], "string"),
    "env_os_name": ([], "string"),
    "exit_process": (["int"], "void"),
}

BUILTIN_C_MAPPING: Dict[str, str] = {
    "strlen": "gpx_str_len",
    "str_len": "gpx_str_len",
    "str_concat": "gpx_str_concat",
    "substr": "gpx_substr",
    "str_char_at": "gpx_str_char_at",
    "str_contains": "gpx_str_contains",
    "str_starts_with": "gpx_str_starts_with",
    "str_ends_with": "gpx_str_ends_with",
    "str_index_of": "gpx_str_index_of",
    "int_to_str": "gpx_int_to_str",
    "str_from_int": "gpx_int_to_str",
    "str_to_int": "gpx_str_to_int",
    "str_to_upper": "gpx_str_to_upper",
    "str_to_lower": "gpx_str_to_lower",
    "str_trim": "gpx_str_trim",
    "str_cmp": "gpx_str_cmp",
    "char_to_str": "gpx_char_to_str",
    "str_repeat": "gpx_str_repeat",
    "str_replace": "gpx_str_replace",
    "fopen": "gpx_fopen",
    "fclose": "gpx_fclose",
    "fread": "gpx_fread",
    "fwrite": "gpx_fwrite",
    "fseek": "gpx_fseek",
    "ftell": "gpx_ftell",
    "feof": "gpx_feof",
    "fflush": "gpx_fflush",
    "read_file": "gpx_read_file",
    "write_file": "gpx_write_file",
    "append_file": "gpx_append_file",
    "file_exists": "gpx_file_exists",
    "file_remove": "gpx_file_remove",
    "min": "gpx_min",
    "max": "gpx_max",
    "draw_init": "gpx_draw_init",
    "draw_clear": "gpx_draw_clear",
    "draw_set_pen": "gpx_draw_set_pen",
    "draw_pen_up": "gpx_draw_pen_up",
    "draw_pen_down": "gpx_draw_pen_down",
    "draw_forward": "gpx_draw_forward",
    "draw_backward": "gpx_draw_backward",
    "draw_left": "gpx_draw_left",
    "draw_right": "gpx_draw_right",
    "draw_goto": "gpx_draw_goto",
    "draw_get_x": "gpx_draw_get_x",
    "draw_get_y": "gpx_draw_get_y",
    "draw_get_angle": "gpx_draw_get_angle",
    "draw_line": "gpx_draw_line",
    "draw_rect": "gpx_draw_rect",
    "draw_circle": "gpx_draw_circle",
    "draw_render_ppm": "gpx_draw_render_ppm",
    "draw_render_svg": "gpx_draw_render_svg",
    "sound_beep": "gpx_sound_beep",
    "sound_note_to_freq": "gpx_sound_note_to_freq",
    "sound_play_note": "gpx_sound_play_note",
    "sound_rest": "gpx_sound_rest",
    "sound_sfx_laser": "gpx_sound_sfx_laser",
    "sound_sfx_jump": "gpx_sound_sfx_jump",
    "sound_sfx_coin": "gpx_sound_sfx_coin",
    "sound_sfx_explosion": "gpx_sound_sfx_explosion",
    "sound_sfx_powerup": "gpx_sound_sfx_powerup",
    "sound_sfx_gameover": "gpx_sound_sfx_gameover",
    "sound_synth_tone": "gpx_sound_synth_tone",
    "sound_export_wav": "gpx_sound_export_wav",
    "sound_save_sfx_wav": "gpx_sound_save_sfx_wav",
    "time_now_ms": "gpx_time_now_ms",
    "time_now_sec": "gpx_time_now_sec",
    "sleep_ms": "gpx_sleep_ms",
    "env_get": "gpx_env_get",
    "env_os_name": "gpx_env_os_name",
    "exit_process": "exit",
}


class CCodeGen:
    def __init__(self):
        pass

    def generate(self, module: IRModule) -> str:
        lines: List[str] = [
            "// Auto-generated by GPX Compiler",
            "#include <stdio.h>",
            "#include <stdbool.h>",
            "#include <stdint.h>",
            "#include <stdarg.h>",
            "#include <stdlib.h>",
            "#include <string.h>",
            "#include <ctype.h>",
            "#include <math.h>",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "// Bare-metal RISC-V environment (CDAC VEGA SDK)",
            "int abs(int j);",
            "int rand(void);",
            "void* malloc(size_t size);",
            "void free(void* ptr);",
            "void* realloc(void* ptr, size_t size);",
            "void exit(int status);",
            "char* getenv(const char* name);",
            "long long strtoll(const char* nptr, char** endptr, int base);",
            "#elif defined(_WIN32)",
            "#define WIN32_LEAN_AND_MEAN",
            "#define NOGDI",
            "#define NOUSER",
            "#include <windows.h>",
            "#include <time.h>",
            "#else",
            "#include <time.h>",
            "#include <unistd.h>",
            "#include <sys/time.h>",
            "#endif",
            "",
            "// --- Built-in Runtime Functions ---",
            'static void gpx_print_int(int64_t val) { printf("%lld\\n", (long long)val); }',
            'static void gpx_print_double(double val) { printf("%g\\n", val); }',
            'static void gpx_print_str(const char* val) { printf("%s\\n", val ? val : "(null)"); }',
            'static void gpx_print_char(char val) { printf("%c\\n", val); }',
            'static void gpx_print_bool(bool val) { printf("%s\\n", val ? "true" : "false"); }',
            "",
            "static void gpx_printf(const char* fmt, ...) {",
            "    if (!fmt) return;",
            "    va_list args;",
            "    va_start(args, fmt);",
            "    const char* p = fmt;",
            "    while (*p) {",
            "        if (*p != '%') {",
            "            putchar(*p);",
            "            p++;",
            "            continue;",
            "        }",
            "        p++;",
            "        if (*p == '%') {",
            "            putchar('%');",
            "            p++;",
            "            continue;",
            "        }",
            "        if (*p == '\\0') break;",
            "",
            "        char spec[32];",
            "        int s_idx = 0;",
            "        spec[s_idx++] = '%';",
            "        while (*p && (*p == '-' || *p == '+' || *p == ' ' || *p == '#' || *p == '0' || (*p >= '0' && *p <= '9') || *p == '.')) {",
            "            if (s_idx < 28) spec[s_idx++] = *p;",
            "            p++;",
            "        }",
            "        while (*p == 'l') p++;",
            "        char type_ch = *p;",
            "        if (type_ch == '\\0') break;",
            "        p++;",
            "",
            "        if (type_ch == 'b') {",
            "            int64_t b = va_arg(args, int64_t);",
            '            fputs(b ? "true" : "false", stdout);',
            "        } else if (type_ch == 's') {",
            "            const char* s = va_arg(args, const char*);",
            "            if (s_idx == 1) {",
            '                fputs(s ? s : "(null)", stdout);',
            "            } else {",
            "                spec[s_idx++] = 's';",
            "                spec[s_idx] = '\\0';",
            '                printf(spec, s ? s : "(null)");',
            "            }",
            "        } else if (type_ch == 'c') {",
            "            int c = (int)va_arg(args, int64_t);",
            "            putchar(c);",
            "        } else if (type_ch == 'f' || type_ch == 'e' || type_ch == 'E' || type_ch == 'g' || type_ch == 'G') {",
            "            double d = va_arg(args, double);",
            "            spec[s_idx++] = type_ch;",
            "            spec[s_idx] = '\\0';",
            "            printf(spec, d);",
            "        } else if (type_ch == 'd' || type_ch == 'i') {",
            "            int64_t v = va_arg(args, int64_t);",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'd';",
            "            spec[s_idx] = '\\0';",
            "            printf(spec, (long long)v);",
            "        } else if (type_ch == 'u') {",
            "            uint64_t v = (uint64_t)va_arg(args, int64_t);",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'u';",
            "            spec[s_idx] = '\\0';",
            "            printf(spec, (unsigned long long)v);",
            "        } else if (type_ch == 'x' || type_ch == 'X') {",
            "            uint64_t v = (uint64_t)va_arg(args, int64_t);",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = type_ch;",
            "            spec[s_idx] = '\\0';",
            "            printf(spec, (unsigned long long)v);",
            "        } else if (type_ch == 'o') {",
            "            uint64_t v = (uint64_t)va_arg(args, int64_t);",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'l';",
            "            spec[s_idx++] = 'o';",
            "            spec[s_idx] = '\\0';",
            "            printf(spec, (unsigned long long)v);",
            "        } else {",
            "            putchar('%');",
            "            putchar(type_ch);",
            "        }",
            "    }",
            "    va_end(args);",
            "}",
            "",
            "// --- Built-in String Helpers ---",
            "static int64_t gpx_str_len(const char* s) {",
            "    return s ? (int64_t)strlen(s) : 0;",
            "}",
            "",
            "static const char* gpx_str_concat(const char* s1, const char* s2) {",
            '    if (!s1) s1 = "";',
            '    if (!s2) s2 = "";',
            "    size_t len1 = strlen(s1);",
            "    size_t len2 = strlen(s2);",
            "    char* res = (char*)malloc(len1 + len2 + 1);",
            '    if (!res) return "";',
            "    memcpy(res, s1, len1);",
            "    memcpy(res + len1, s2, len2);",
            "    res[len1 + len2] = '\\0';",
            "    return res;",
            "}",
            "",
            "static const char* gpx_substr(const char* s, int64_t start, int64_t length) {",
            '    if (!s) return "";',
            "    int64_t s_len = (int64_t)strlen(s);",
            "    if (start < 0) start = 0;",
            "    if (start >= s_len || length <= 0) {",
            "        char* res = (char*)malloc(1);",
            "        if (res) res[0] = '\\0';",
            '        return res ? res : "";',
            "    }",
            "    if (start + length > s_len) {",
            "        length = s_len - start;",
            "    }",
            "    char* res = (char*)malloc((size_t)length + 1);",
            '    if (!res) return "";',
            "    memcpy(res, s + start, (size_t)length);",
            "    res[length] = '\\0';",
            "    return res;",
            "}",
            "",
            "static char gpx_str_char_at(const char* s, int64_t idx) {",
            "    if (!s || idx < 0 || idx >= (int64_t)strlen(s)) {",
            '        fprintf(stderr, "GPX Runtime Error: String index out of bounds in str_char_at\\n");',
            "        exit(1);",
            "    }",
            "    return s[idx];",
            "}",
            "",
            "static bool gpx_str_contains(const char* s, const char* sub) {",
            "    if (!s || !sub) return false;",
            "    return strstr(s, sub) != NULL;",
            "}",
            "",
            "static bool gpx_str_starts_with(const char* s, const char* prefix) {",
            "    if (!s || !prefix) return false;",
            "    size_t len_p = strlen(prefix);",
            "    size_t len_s = strlen(s);",
            "    if (len_p > len_s) return false;",
            "    return strncmp(s, prefix, len_p) == 0;",
            "}",
            "",
            "static bool gpx_str_ends_with(const char* s, const char* suffix) {",
            "    if (!s || !suffix) return false;",
            "    size_t len_s = strlen(s);",
            "    size_t len_suf = strlen(suffix);",
            "    if (len_suf > len_s) return false;",
            "    return strcmp(s + (len_s - len_suf), suffix) == 0;",
            "}",
            "",
            "static int64_t gpx_str_index_of(const char* s, const char* sub) {",
            "    if (!s || !sub) return -1;",
            "    char* pos = strstr(s, sub);",
            "    if (!pos) return -1;",
            "    return (int64_t)(pos - s);",
            "}",
            "",
            "static const char* gpx_int_to_str(int64_t val) {",
            "    char* buf = (char*)malloc(32);",
            '    if (!buf) return "0";',
            '    snprintf(buf, 32, "%lld", (long long)val);',
            "    return buf;",
            "}",
            "",
            "static int64_t gpx_str_to_int(const char* s) {",
            "    if (!s) return 0;",
            "    while (*s && isspace((unsigned char)*s)) s++;",
            "    if (!*s) return 0;",
            "    char* endptr = NULL;",
            "    long long val = strtoll(s, &endptr, 10);",
            "    return (int64_t)val;",
            "}",
            "",
            "static const char* gpx_str_to_upper(const char* s) {",
            '    if (!s) return "";',
            "    size_t len = strlen(s);",
            "    char* res = (char*)malloc(len + 1);",
            '    if (!res) return "";',
            "    for (size_t i = 0; i < len; i++) {",
            "        res[i] = (char)toupper((unsigned char)s[i]);",
            "    }",
            "    res[len] = '\\0';",
            "    return res;",
            "}",
            "",
            "static const char* gpx_str_to_lower(const char* s) {",
            '    if (!s) return "";',
            "    size_t len = strlen(s);",
            "    char* res = (char*)malloc(len + 1);",
            '    if (!res) return "";',
            "    for (size_t i = 0; i < len; i++) {",
            "        res[i] = (char)tolower((unsigned char)s[i]);",
            "    }",
            "    res[len] = '\\0';",
            "    return res;",
            "}",
            "",
            "static const char* gpx_str_trim(const char* s) {",
            '    if (!s) return "";',
            "    while (*s && isspace((unsigned char)*s)) s++;",
            "    if (!*s) {",
            "        char* res = (char*)malloc(1);",
            "        if (res) res[0] = '\\0';",
            '        return res ? res : "";',
            "    }",
            "    const char* end = s + strlen(s) - 1;",
            "    while (end > s && isspace((unsigned char)*end)) end--;",
            "    size_t len = (size_t)(end - s + 1);",
            "    char* res = (char*)malloc(len + 1);",
            '    if (!res) return "";',
            "    memcpy(res, s, len);",
            "    res[len] = '\\0';",
            "    return res;",
            "}",
            "",
            "static int64_t gpx_str_cmp(const char* s1, const char* s2) {",
            "    if (s1 == s2) return 0;",
            "    if (!s1) return -1;",
            "    if (!s2) return 1;",
            "    int c = strcmp(s1, s2);",
            "    return (c > 0) ? 1 : ((c < 0) ? -1 : 0);",
            "}",
            "",
            "static const char* gpx_char_to_str(char ch) {",
            "    char* buf = (char*)malloc(2);",
            '    if (!buf) return "";',
            "    buf[0] = ch;",
            "    buf[1] = '\\0';",
            "    return buf;",
            "}",
            "",
            "static const char* gpx_str_repeat(const char* s, int64_t count) {",
            "    if (!s || count <= 0) {",
            "        char* res = (char*)malloc(1);",
            "        if (res) res[0] = '\\0';",
            '        return res ? res : "";',
            "    }",
            "    size_t len = strlen(s);",
            "    size_t total = len * (size_t)count;",
            "    char* res = (char*)malloc(total + 1);",
            '    if (!res) return "";',
            "    for (int64_t i = 0; i < count; i++) {",
            "        memcpy(res + (i * len), s, len);",
            "    }",
            "    res[total] = '\\0';",
            "    return res;",
            "}",
            "",
            "static const char* gpx_str_replace(const char* s, const char* old_sub, const char* new_sub) {",
            '    if (!s) return "";',
            "    if (!old_sub || !*old_sub) {",
            "        size_t len = strlen(s);",
            "        char* res = (char*)malloc(len + 1);",
            '        if (!res) return "";',
            "        strcpy(res, s);",
            "        return res;",
            "    }",
            '    if (!new_sub) new_sub = "";',
            "    size_t old_len = strlen(old_sub);",
            "    size_t new_len = strlen(new_sub);",
            "    int count = 0;",
            "    const char* p = s;",
            "    while ((p = strstr(p, old_sub)) != NULL) {",
            "        count++;",
            "        p += old_len;",
            "    }",
            "    size_t s_len = strlen(s);",
            "    size_t final_len = s_len + count * (new_len - old_len);",
            "    char* res = (char*)malloc(final_len + 1);",
            '    if (!res) return "";',
            "    char* dst = res;",
            "    p = s;",
            "    while (*p) {",
            "        const char* found = strstr(p, old_sub);",
            "        if (found == p) {",
            "            memcpy(dst, new_sub, new_len);",
            "            dst += new_len;",
            "            p += old_len;",
            "        } else if (found) {",
            "            size_t chunk = (size_t)(found - p);",
            "            memcpy(dst, p, chunk);",
            "            dst += chunk;",
            "            p = found;",
            "        } else {",
            "            size_t chunk = strlen(p);",
            "            memcpy(dst, p, chunk);",
            "            dst += chunk;",
            "            break;",
            "        }",
            "    }",
            "    *dst = '\\0';",
            "    return res;",
            "}",
            "",
            "// --- File I/O Runtime Functions ---",
            "static void* gpx_fopen(const char* path, const char* mode) {",
            "    if (!path || !mode) return NULL;",
            "    return (void*)fopen(path, mode);",
            "}",
            "",
            "static int64_t gpx_fclose(void* stream) {",
            "    if (!stream) return -1;",
            "    return (int64_t)fclose((FILE*)stream);",
            "}",
            "",
            "static int64_t gpx_fread(void* ptr, int64_t size, int64_t count, void* stream) {",
            "    if (!ptr || !stream || size <= 0 || count <= 0) return 0;",
            "    return (int64_t)fread(ptr, (size_t)size, (size_t)count, (FILE*)stream);",
            "}",
            "",
            "static int64_t gpx_fwrite(const void* ptr, int64_t size, int64_t count, void* stream) {",
            "    if (!ptr || !stream || size <= 0 || count <= 0) return 0;",
            "    return (int64_t)fwrite(ptr, (size_t)size, (size_t)count, (FILE*)stream);",
            "}",
            "",
            "static int64_t gpx_fseek(void* stream, int64_t offset, int64_t whence) {",
            "    if (!stream) return -1;",
            "    return (int64_t)fseek((FILE*)stream, (long)offset, (int)whence);",
            "}",
            "",
            "static int64_t gpx_ftell(void* stream) {",
            "    if (!stream) return -1;",
            "    return (int64_t)ftell((FILE*)stream);",
            "}",
            "",
            "static int64_t gpx_feof(void* stream) {",
            "    if (!stream) return 1;",
            "    return (int64_t)feof((FILE*)stream);",
            "}",
            "",
            "static int64_t gpx_fflush(void* stream) {",
            "    if (!stream) return 0;",
            "    return (int64_t)fflush((FILE*)stream);",
            "}",
            "",
            "static const char* gpx_read_file(const char* path) {",
            "    if (!path) return \"\";",
            "    FILE* f = fopen(path, \"rb\");",
            "    if (!f) return \"\";",
            "    fseek(f, 0, SEEK_END);",
            "    long sz = ftell(f);",
            "    fseek(f, 0, SEEK_SET);",
            "    if (sz < 0) { fclose(f); return \"\"; }",
            "    char* buf = (char*)malloc(sz + 1);",
            "    if (!buf) { fclose(f); return \"\"; }",
            "    size_t read_bytes = fread(buf, 1, sz, f);",
            "    buf[read_bytes] = '\\0';",
            "    fclose(f);",
            "    return buf;",
            "}",
            "",
            "static int64_t gpx_write_file(const char* path, const char* content) {",
            "    if (!path) return 0;",
            "    FILE* f = fopen(path, \"w\");",
            "    if (!f) return 0;",
            "    if (content) {",
            "        fputs(content, f);",
            "    }",
            "    fclose(f);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_append_file(const char* path, const char* content) {",
            "    if (!path) return 0;",
            "    FILE* f = fopen(path, \"a\");",
            "    if (!f) return 0;",
            "    if (content) {",
            "        fputs(content, f);",
            "    }",
            "    fclose(f);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_file_exists(const char* path) {",
            "    if (!path) return 0;",
            "    FILE* f = fopen(path, \"r\");",
            "    if (f) {",
            "        fclose(f);",
            "        return 1;",
            "    }",
            "    return 0;",
            "}",
            "",
            "static int64_t gpx_file_remove(const char* path) {",
            "    if (!path) return -1;",
            "    return (int64_t)remove(path);",
            "}",
            "",
            "static inline double gpx_min(double a, double b) { return (a < b) ? a : b; }",
            "static inline double gpx_max(double a, double b) { return (a > b) ? a : b; }",
            "",
            "// --- 2D Turtle & Canvas Runtime (<draw.gpx>) ---",
            "static int gpx_draw_width = 300;",
            "static int gpx_draw_height = 300;",
            "static double gpx_draw_x = 150.0;",
            "static double gpx_draw_y = 150.0;",
            "static double gpx_draw_angle = 0.0;",
            "static int gpx_draw_pen_down_flag = 1;",
            "static uint8_t gpx_draw_r = 0, gpx_draw_g = 0, gpx_draw_b = 0;",
            "static int gpx_draw_pen_size = 1;",
            "static uint8_t* gpx_draw_canvas = NULL; // 3 bytes (RGB) per pixel",
            "static char* gpx_draw_svg_buf = NULL;",
            "static size_t gpx_draw_svg_cap = 0;",
            "static size_t gpx_draw_svg_len = 0;",
            "",
            "static void gpx_draw_svg_append(const char* elem) {",
            "    if (!elem) return;",
            "    size_t elen = strlen(elem);",
            "    if (gpx_draw_svg_len + elen + 1 >= gpx_draw_svg_cap) {",
            "        size_t ncap = (gpx_draw_svg_cap == 0) ? 4096 : (gpx_draw_svg_cap * 2 + elen + 256);",
            "        char* nbuf = (char*)realloc(gpx_draw_svg_buf, ncap);",
            "        if (!nbuf) return;",
            "        gpx_draw_svg_buf = nbuf;",
            "        gpx_draw_svg_cap = ncap;",
            "    }",
            "    memcpy(gpx_draw_svg_buf + gpx_draw_svg_len, elem, elen);",
            "    gpx_draw_svg_len += elen;",
            "    gpx_draw_svg_buf[gpx_draw_svg_len] = '\\0';",
            "}",
            "",
            "static void gpx_draw_ensure_canvas(void) {",
            "    if (!gpx_draw_canvas) {",
            "        gpx_draw_canvas = (uint8_t*)malloc((size_t)gpx_draw_width * (size_t)gpx_draw_height * 3);",
            "        if (gpx_draw_canvas) memset(gpx_draw_canvas, 255, (size_t)gpx_draw_width * (size_t)gpx_draw_height * 3);",
            "    }",
            "}",
            "",
            "static int64_t gpx_draw_init(int64_t w, int64_t h) {",
            "    if (w < 1) w = 300;",
            "    if (h < 1) h = 300;",
            "    gpx_draw_width = (int)w;",
            "    gpx_draw_height = (int)h;",
            "    gpx_draw_x = (double)(w / 2);",
            "    gpx_draw_y = (double)(h / 2);",
            "    gpx_draw_angle = 0.0;",
            "    gpx_draw_pen_down_flag = 1;",
            "    gpx_draw_r = 0; gpx_draw_g = 0; gpx_draw_b = 0;",
            "    gpx_draw_pen_size = 1;",
            "    if (gpx_draw_canvas) free(gpx_draw_canvas);",
            "    gpx_draw_canvas = (uint8_t*)malloc((size_t)w * (size_t)h * 3);",
            "    if (gpx_draw_canvas) memset(gpx_draw_canvas, 255, (size_t)w * (size_t)h * 3);",
            "    if (gpx_draw_svg_buf) { gpx_draw_svg_len = 0; gpx_draw_svg_buf[0] = '\\0'; }",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_clear(int64_t r, int64_t g, int64_t b) {",
            "    gpx_draw_ensure_canvas();",
            "    if (!gpx_draw_canvas) return 0;",
            "    uint8_t ur = (uint8_t)(r < 0 ? 0 : (r > 255 ? 255 : r));",
            "    uint8_t ug = (uint8_t)(g < 0 ? 0 : (g > 255 ? 255 : g));",
            "    uint8_t ub = (uint8_t)(b < 0 ? 0 : (b > 255 ? 255 : b));",
            "    for (int i = 0; i < gpx_draw_width * gpx_draw_height; i++) {",
            "        gpx_draw_canvas[i * 3 + 0] = ur;",
            "        gpx_draw_canvas[i * 3 + 1] = ug;",
            "        gpx_draw_canvas[i * 3 + 2] = ub;",
            "    }",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_set_pen(int64_t r, int64_t g, int64_t b, int64_t size) {",
            "    gpx_draw_r = (uint8_t)(r < 0 ? 0 : (r > 255 ? 255 : r));",
            "    gpx_draw_g = (uint8_t)(g < 0 ? 0 : (g > 255 ? 255 : g));",
            "    gpx_draw_b = (uint8_t)(b < 0 ? 0 : (b > 255 ? 255 : b));",
            "    gpx_draw_pen_size = (int)(size < 1 ? 1 : size);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_pen_up(void) { gpx_draw_pen_down_flag = 0; return 1; }",
            "static int64_t gpx_draw_pen_down(void) { gpx_draw_pen_down_flag = 1; return 1; }",
            "",
            "static void gpx_draw_put_pixel(int x, int y, uint8_t r, uint8_t g, uint8_t b) {",
            "    gpx_draw_ensure_canvas();",
            "    if (!gpx_draw_canvas) return;",
            "    if (x >= 0 && x < gpx_draw_width && y >= 0 && y < gpx_draw_height) {",
            "        int idx = (y * gpx_draw_width + x) * 3;",
            "        gpx_draw_canvas[idx + 0] = r;",
            "        gpx_draw_canvas[idx + 1] = g;",
            "        gpx_draw_canvas[idx + 2] = b;",
            "    }",
            "}",
            "",
            "static void gpx_draw_line_internal(int x0, int y0, int x1, int y1, uint8_t r, uint8_t g, uint8_t b, int sz) {",
            "    int dx = abs(x1 - x0), dy = abs(y1 - y0);",
            "    int sx = (x0 < x1) ? 1 : -1, sy = (y0 < y1) ? 1 : -1;",
            "    int err = dx - dy;",
            "    while (1) {",
            "        for (int py = y0 - sz / 2; py <= y0 + (sz - 1) / 2; py++) {",
            "            for (int px = x0 - sz / 2; px <= x0 + (sz - 1) / 2; px++) {",
            "                gpx_draw_put_pixel(px, py, r, g, b);",
            "            }",
            "        }",
            "        if (x0 == x1 && y0 == y1) break;",
            "        int e2 = 2 * err;",
            "        if (e2 > -dy) { err -= dy; x0 += sx; }",
            "        if (e2 < dx) { err += dx; y0 += sy; }",
            "    }",
            "}",
            "",
            "static int64_t gpx_draw_forward(double dist) {",
            "    double rad = gpx_draw_angle * 3.141592653589793 / 180.0;",
            "    double nx = gpx_draw_x + dist * cos(rad);",
            "    double ny = gpx_draw_y + dist * sin(rad);",
            "    if (gpx_draw_pen_down_flag) {",
            "        gpx_draw_line_internal((int)gpx_draw_x, (int)gpx_draw_y, (int)nx, (int)ny, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        char tmp[256];",
            "        snprintf(tmp, sizeof(tmp), \"  <line x1=\\\"%.1f\\\" y1=\\\"%.1f\\\" x2=\\\"%.1f\\\" y2=\\\"%.1f\\\" stroke=\\\"rgb(%d,%d,%d)\\\" stroke-width=\\\"%d\\\" stroke-linecap=\\\"round\\\"/>\\n\", gpx_draw_x, gpx_draw_y, nx, ny, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        gpx_draw_svg_append(tmp);",
            "    }",
            "    gpx_draw_x = nx; gpx_draw_y = ny;",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_backward(double dist) { return gpx_draw_forward(-dist); }",
            "static int64_t gpx_draw_left(double deg) { gpx_draw_angle = fmod(gpx_draw_angle - deg, 360.0); return 1; }",
            "static int64_t gpx_draw_right(double deg) { gpx_draw_angle = fmod(gpx_draw_angle + deg, 360.0); return 1; }",
            "static int64_t gpx_draw_goto(double x, double y) {",
            "    if (gpx_draw_pen_down_flag) {",
            "        gpx_draw_line_internal((int)gpx_draw_x, (int)gpx_draw_y, (int)x, (int)y, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        char tmp[256];",
            "        snprintf(tmp, sizeof(tmp), \"  <line x1=\\\"%.1f\\\" y1=\\\"%.1f\\\" x2=\\\"%.1f\\\" y2=\\\"%.1f\\\" stroke=\\\"rgb(%d,%d,%d)\\\" stroke-width=\\\"%d\\\" stroke-linecap=\\\"round\\\"/>\\n\", gpx_draw_x, gpx_draw_y, x, y, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        gpx_draw_svg_append(tmp);",
            "    }",
            "    gpx_draw_x = x; gpx_draw_y = y;",
            "    return 1;",
            "}",
            "",
            "static double gpx_draw_get_x(void) { return gpx_draw_x; }",
            "static double gpx_draw_get_y(void) { return gpx_draw_y; }",
            "static double gpx_draw_get_angle(void) { return gpx_draw_angle; }",
            "",
            "static int64_t gpx_draw_line(int64_t x1, int64_t y1, int64_t x2, int64_t y2) {",
            "    gpx_draw_line_internal((int)x1, (int)y1, (int)x2, (int)y2, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "    char tmp[256];",
            "    snprintf(tmp, sizeof(tmp), \"  <line x1=\\\"%lld\\\" y1=\\\"%lld\\\" x2=\\\"%lld\\\" y2=\\\"%lld\\\" stroke=\\\"rgb(%d,%d,%d)\\\" stroke-width=\\\"%d\\\" stroke-linecap=\\\"round\\\"/>\\n\", (long long)x1, (long long)y1, (long long)x2, (long long)y2, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "    gpx_draw_svg_append(tmp);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_rect(int64_t x, int64_t y, int64_t w, int64_t h, int64_t fill) {",
            "    char tmp[256];",
            "    if (fill) {",
            "        for (int py = (int)y; py < (int)(y + h); py++) {",
            "            for (int px = (int)x; px < (int)(x + w); px++) {",
            "                gpx_draw_put_pixel(px, py, gpx_draw_r, gpx_draw_g, gpx_draw_b);",
            "            }",
            "        }",
            "        snprintf(tmp, sizeof(tmp), \"  <rect x=\\\"%lld\\\" y=\\\"%lld\\\" width=\\\"%lld\\\" height=\\\"%lld\\\" fill=\\\"rgb(%d,%d,%d)\\\"/>\\n\", (long long)x, (long long)y, (long long)w, (long long)h, gpx_draw_r, gpx_draw_g, gpx_draw_b);",
            "    } else {",
            "        gpx_draw_line_internal((int)x, (int)y, (int)(x + w), (int)y, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        gpx_draw_line_internal((int)(x + w), (int)y, (int)(x + w), (int)(y + h), gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        gpx_draw_line_internal((int)(x + w), (int)(y + h), (int)x, (int)(y + h), gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        gpx_draw_line_internal((int)x, (int)(y + h), (int)x, (int)y, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "        snprintf(tmp, sizeof(tmp), \"  <rect x=\\\"%lld\\\" y=\\\"%lld\\\" width=\\\"%lld\\\" height=\\\"%lld\\\" fill=\\\"none\\\" stroke=\\\"rgb(%d,%d,%d)\\\" stroke-width=\\\"%d\\\"/>\\n\", (long long)x, (long long)y, (long long)w, (long long)h, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "    }",
            "    gpx_draw_svg_append(tmp);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_circle(int64_t cx, int64_t cy, int64_t rad, int64_t fill) {",
            "    int r2 = (int)(rad * rad);",
            "    for (int y = (int)(cy - rad); y <= (int)(cy + rad); y++) {",
            "        for (int x = (int)(cx - rad); x <= (int)(cx + rad); x++) {",
            "            int d2 = (x - (int)cx) * (x - (int)cx) + (y - (int)cy) * (y - (int)cy);",
            "            if (fill) {",
            "                if (d2 <= r2) gpx_draw_put_pixel(x, y, gpx_draw_r, gpx_draw_g, gpx_draw_b);",
            "            } else {",
            "                if (abs(d2 - r2) <= (int)(rad * 1.5)) gpx_draw_put_pixel(x, y, gpx_draw_r, gpx_draw_g, gpx_draw_b);",
            "            }",
            "        }",
            "    }",
            "    char tmp[256];",
            "    if (fill) {",
            "        snprintf(tmp, sizeof(tmp), \"  <circle cx=\\\"%lld\\\" cy=\\\"%lld\\\" r=\\\"%lld\\\" fill=\\\"rgb(%d,%d,%d)\\\"/>\\n\", (long long)cx, (long long)cy, (long long)rad, gpx_draw_r, gpx_draw_g, gpx_draw_b);",
            "    } else {",
            "        snprintf(tmp, sizeof(tmp), \"  <circle cx=\\\"%lld\\\" cy=\\\"%lld\\\" r=\\\"%lld\\\" fill=\\\"none\\\" stroke=\\\"rgb(%d,%d,%d)\\\" stroke-width=\\\"%d\\\"/>\\n\", (long long)cx, (long long)cy, (long long)rad, gpx_draw_r, gpx_draw_g, gpx_draw_b, gpx_draw_pen_size);",
            "    }",
            "    gpx_draw_svg_append(tmp);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_render_ppm(const char* path) {",
            "    gpx_draw_ensure_canvas();",
            "    if (!path || !gpx_draw_canvas) return 0;",
            "    FILE* f = fopen(path, \"wb\");",
            "    if (!f) return 0;",
            "    fprintf(f, \"P3\\n%d %d\\n255\\n\", gpx_draw_width, gpx_draw_height);",
            "    for (int y = 0; y < gpx_draw_height; y++) {",
            "        for (int x = 0; x < gpx_draw_width; x++) {",
            "            int idx = (y * gpx_draw_width + x) * 3;",
            "            fprintf(f, \"%d %d %d \", gpx_draw_canvas[idx + 0], gpx_draw_canvas[idx + 1], gpx_draw_canvas[idx + 2]);",
            "        }",
            "        fprintf(f, \"\\n\");",
            "    }",
            "    fclose(f);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_draw_render_svg(const char* path) {",
            "    if (!path) return 0;",
            "    FILE* f = fopen(path, \"w\");",
            "    if (!f) return 0;",
            "    fprintf(f, \"<svg xmlns=\\\"http://www.w3.org/2000/svg\\\" width=\\\"%d\\\" height=\\\"%d\\\">\\n\", gpx_draw_width, gpx_draw_height);",
            "    fprintf(f, \"  <rect width=\\\"100%%\\\" height=\\\"100%%\\\" fill=\\\"white\\\"/>\\n\");",
            "    if (gpx_draw_svg_buf && gpx_draw_svg_len > 0) {",
            "        fputs(gpx_draw_svg_buf, f);",
            "    }",
            "    fprintf(f, \"</svg>\\n\");",
            "    fclose(f);",
            "    return 1;",
            "}",
            "",
            "// --- 8-Bit Audio & Sound Synthesizer Runtime (<sound.gpx>) ---",
            "#ifdef _WIN32",
            "#ifndef WIN32_LEAN_AND_MEAN",
            "#define WIN32_LEAN_AND_MEAN",
            "#endif",
            "#ifndef NOGDI",
            "#define NOGDI",
            "#endif",
            "#include <windows.h>",
            "#include <mmsystem.h>",
            "#endif",
            "",
            "static int64_t gpx_sound_note_to_freq(const char* note_str) {",
            "    if (!note_str || !*note_str) return 0;",
            "    while (*note_str == ' ' || *note_str == '\\t') note_str++;",
            "    if (!*note_str) return 0;",
            "    char upper[16];",
            "    int len = 0;",
            "    for (int i = 0; note_str[i] && len < 15; i++) {",
            "        upper[len++] = (char)toupper((unsigned char)note_str[i]);",
            "    }",
            "    upper[len] = '\\0';",
            "    if (strcmp(upper, \"REST\") == 0 || strcmp(upper, \"PAUSE\") == 0 || strcmp(upper, \"0\") == 0) return 0;",
            "    int octave = 4;",
            "    char n_buf[8];",
            "    int n_len = 0;",
            "    int idx = 0;",
            "    while (idx < len && !isdigit((unsigned char)upper[idx]) && upper[idx] != '-') {",
            "        n_buf[n_len++] = upper[idx++];",
            "    }",
            "    n_buf[n_len] = '\\0';",
            "    if (idx < len) octave = atoi(upper + idx);",
            "    int semitone = 0;",
            "    if (strcmp(n_buf, \"C\") == 0 || strcmp(n_buf, \"B#\") == 0) semitone = 0;",
            "    else if (strcmp(n_buf, \"C#\") == 0 || strcmp(n_buf, \"DB\") == 0 || strcmp(n_buf, \"CS\") == 0) semitone = 1;",
            "    else if (strcmp(n_buf, \"D\") == 0) semitone = 2;",
            "    else if (strcmp(n_buf, \"D#\") == 0 || strcmp(n_buf, \"EB\") == 0 || strcmp(n_buf, \"DS\") == 0) semitone = 3;",
            "    else if (strcmp(n_buf, \"E\") == 0 || strcmp(n_buf, \"FB\") == 0) semitone = 4;",
            "    else if (strcmp(n_buf, \"F\") == 0 || strcmp(n_buf, \"E#\") == 0) semitone = 5;",
            "    else if (strcmp(n_buf, \"F#\") == 0 || strcmp(n_buf, \"GB\") == 0 || strcmp(n_buf, \"FS\") == 0) semitone = 6;",
            "    else if (strcmp(n_buf, \"G\") == 0) semitone = 7;",
            "    else if (strcmp(n_buf, \"G#\") == 0 || strcmp(n_buf, \"AB\") == 0 || strcmp(n_buf, \"GS\") == 0) semitone = 8;",
            "    else if (strcmp(n_buf, \"A\") == 0) semitone = 9;",
            "    else if (strcmp(n_buf, \"A#\") == 0 || strcmp(n_buf, \"BB\") == 0 || strcmp(n_buf, \"AS\") == 0) semitone = 10;",
            "    else if (strcmp(n_buf, \"B\") == 0 || strcmp(n_buf, \"CB\") == 0) semitone = 11;",
            "    else return 0;",
            "    int midi = (octave + 1) * 12 + semitone;",
            "    double freq = 440.0 * pow(2.0, (midi - 69) / 12.0);",
            "    return (int64_t)(freq + 0.5);",
            "}",
            "",
            "static int64_t gpx_sound_rest(int64_t dur_ms) {",
            "    if (dur_ms <= 0) return 1;",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    for (volatile long long i = 0; i < (long long)dur_ms * 10000; i++) { __asm__ volatile(\"nop\"); }",
            "#elif defined(_WIN32)",
            "    Sleep((DWORD)dur_ms);",
            "#else",
            "    struct timespec ts;",
            "    ts.tv_sec = dur_ms / 1000;",
            "    ts.tv_nsec = (dur_ms % 1000) * 1000000;",
            "    nanosleep(&ts, NULL);",
            "#endif",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_sound_beep(int64_t freq, int64_t dur) {",
            "    if (freq <= 0 || dur <= 0) return gpx_sound_rest(dur);",
            "#ifdef _WIN32",
            "    DWORD f = (DWORD)(freq < 37 ? 37 : (freq > 32767 ? 32767 : freq));",
            "    Beep(f, (DWORD)dur);",
            "    return 1;",
            "#else",
            "    return gpx_sound_rest(dur);",
            "#endif",
            "}",
            "",
            "static int64_t gpx_sound_play_note(const char* note_str, int64_t dur) {",
            "    int64_t freq = gpx_sound_note_to_freq(note_str);",
            "    if (freq <= 0) return gpx_sound_rest(dur);",
            "    return gpx_sound_beep(freq, dur);",
            "}",
            "",
            "static void gpx_sound_write_wav_header(FILE* f, int num_samples, int sample_rate) {",
            "    uint32_t data_bytes = (uint32_t)(num_samples * 2);",
            "    uint32_t riff_chunk_size = 36 + data_bytes;",
            "    uint32_t sub1_size = 16;",
            "    uint16_t audio_fmt = 1;",
            "    uint16_t num_ch = 1;",
            "    uint32_t s_rate = (uint32_t)sample_rate;",
            "    uint32_t byte_rate = s_rate * 2;",
            "    uint16_t block_align = 2;",
            "    uint16_t bits = 16;",
            "    fwrite(\"RIFF\", 1, 4, f);",
            "    fwrite(&riff_chunk_size, 4, 1, f);",
            "    fwrite(\"WAVEfmt \", 1, 8, f);",
            "    fwrite(&sub1_size, 4, 1, f);",
            "    fwrite(&audio_fmt, 2, 1, f);",
            "    fwrite(&num_ch, 2, 1, f);",
            "    fwrite(&s_rate, 4, 1, f);",
            "    fwrite(&byte_rate, 4, 1, f);",
            "    fwrite(&block_align, 2, 1, f);",
            "    fwrite(&bits, 2, 1, f);",
            "    fwrite(\"data\", 1, 4, f);",
            "    fwrite(&data_bytes, 4, 1, f);",
            "}",
            "",
            "static int64_t gpx_sound_synth_tone(int64_t wtype, int64_t sfreq, int64_t efreq, int64_t dur, int64_t vol) {",
            "    if (sfreq <= 0 && efreq <= 0) return gpx_sound_rest(dur);",
            "    int64_t mid_freq = (sfreq + efreq) / 2;",
            "    return gpx_sound_beep(mid_freq > 0 ? mid_freq : 440, dur);",
            "}",
            "",
            "static int64_t gpx_sound_sfx_laser(void) {",
            "    return gpx_sound_beep(600, 120);",
            "}",
            "static int64_t gpx_sound_sfx_jump(void) {",
            "    return gpx_sound_beep(350, 150);",
            "}",
            "static int64_t gpx_sound_sfx_coin(void) {",
            "    gpx_sound_beep(988, 70);",
            "    gpx_sound_beep(1319, 200);",
            "    return 1;",
            "}",
            "static int64_t gpx_sound_sfx_explosion(void) {",
            "    return gpx_sound_beep(110, 250);",
            "}",
            "static int64_t gpx_sound_sfx_powerup(void) {",
            "    gpx_sound_beep(392, 60);",
            "    gpx_sound_beep(523, 60);",
            "    gpx_sound_beep(659, 60);",
            "    gpx_sound_beep(784, 120);",
            "    return 1;",
            "}",
            "static int64_t gpx_sound_sfx_gameover(void) {",
            "    gpx_sound_beep(330, 140);",
            "    gpx_sound_beep(262, 140);",
            "    gpx_sound_beep(220, 320);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_sound_export_wav(const char* path, int64_t wtype, int64_t freq, int64_t dur) {",
            "    if (!path || dur <= 0) return 0;",
            "    FILE* f = fopen(path, \"wb\");",
            "    if (!f) return 0;",
            "    int sample_rate = 22050;",
            "    int num_samples = (int)((sample_rate * dur) / 1000);",
            "    gpx_sound_write_wav_header(f, num_samples, sample_rate);",
            "    double max_amp = 16000.0;",
            "    double phase = 0.0;",
            "    double phase_inc = (double)freq / (double)sample_rate;",
            "    for (int i = 0; i < num_samples; i++) {",
            "        phase = fmod(phase + phase_inc, 1.0);",
            "        double val = 0.0;",
            "        if (wtype == 0) val = (phase < 0.5) ? max_amp : -max_amp;",
            "        else if (wtype == 1) val = max_amp * sin(2.0 * 3.141592653589793 * phase);",
            "        else if (wtype == 2) val = max_amp * (2.0 * fabs(2.0 * phase - 1.0) - 1.0);",
            "        else if (wtype == 3) val = max_amp * (2.0 * phase - 1.0);",
            "        else val = ((rand() % 65536) - 32768) * 0.5;",
            "        int16_t sample = (int16_t)val;",
            "        fwrite(&sample, sizeof(int16_t), 1, f);",
            "    }",
            "    fclose(f);",
            "    return 1;",
            "}",
            "",
            "static int64_t gpx_sound_save_sfx_wav(const char* path, int64_t sfx_id) {",
            "    int64_t f = 440;",
            "    if (sfx_id == 0) f = 750;",
            "    else if (sfx_id == 1) f = 350;",
            "    else if (sfx_id == 2) f = 1100;",
            "    else if (sfx_id == 3) f = 100;",
            "    else if (sfx_id == 4) f = 600;",
            "    else if (sfx_id == 5) f = 250;",
            "    return gpx_sound_export_wav(path, 0, f, 300);",
            "}",
            "",
            "// --- Built-in Time & Environment Helpers ---",
            "static int64_t gpx_time_now_ms(void) {",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    return 0;",
            "#elif defined(_WIN32)",
            "    FILETIME ft;",
            "    GetSystemTimeAsFileTime(&ft);",
            "    ULARGE_INTEGER uli;",
            "    uli.LowPart = ft.dwLowDateTime;",
            "    uli.HighPart = ft.dwHighDateTime;",
            "    return (int64_t)((uli.QuadPart / 10000) - 11644473600000ULL);",
            "#else",
            "    struct timeval tv;",
            "    gettimeofday(&tv, NULL);",
            "    return (int64_t)tv.tv_sec * 1000 + (int64_t)tv.tv_usec / 1000;",
            "#endif",
            "}",
            "",
            "static int64_t gpx_time_now_sec(void) {",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    return 0;",
            "#else",
            "    return (int64_t)time(NULL);",
            "#endif",
            "}",
            "",
            "static int64_t gpx_sleep_ms(int64_t ms) {",
            "    if (ms <= 0) return 0;",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    for (volatile int64_t i = 0; i < ms * 1000; i++);",
            "#elif defined(_WIN32)",
            "    Sleep((DWORD)ms);",
            "#else",
            "    usleep((useconds_t)(ms * 1000));",
            "#endif",
            "    return ms;",
            "}",
            "",
            "static const char* gpx_env_get(const char* key) {",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    return \"\";",
            "#else",
            "    if (!key) return \"\";",
            "    const char* val = getenv(key);",
            "    return val ? val : \"\";",
            "#endif",
            "}",
            "",
            "static const char* gpx_env_os_name(void) {",
            "#if defined(__riscv) || defined(BARE_METAL)",
            "    return \"vega-baremetal\";",
            "#elif defined(_WIN32)",
            "    return \"windows\";",
            "#elif defined(__APPLE__)",
            "    return \"darwin\";",
            "#elif defined(__linux__)",
            "    return \"linux\";",
            "#else",
            "    return \"unknown\";",
            "#endif",
            "}",
            "",
        ]

        custom_types: Set[str] = set()
        field_type_map: Dict[str, Dict[str, str]] = {}
        for s in getattr(module, "structs", []):
            custom_types.add(s.name)
            field_type_map[s.name] = {f.name: f.type_name for f in s.fields}
        for u in getattr(module, "unions", []):
            custom_types.add(u.name)
            field_type_map[u.name] = {f.name: f.type_name for f in u.fields}
        for e in getattr(module, "enums", []):
            custom_types.add(e.name)

        if getattr(module, "enums", None):
            lines.append("// --- Enum Definitions ---")
            for e in module.enums:
                lines.append(f"typedef enum {e.name} {{")
                variants_strs = []
                for v in e.variants:
                    if v.value is not None and hasattr(v.value, "value"):
                        variants_strs.append(f"    {v.name} = {v.value.value}")
                    else:
                        variants_strs.append(f"    {v.name}")
                lines.append(",\n".join(variants_strs))
                lines.append(f"}} {e.name};")
                lines.append("")

        if getattr(module, "structs", None):
            lines.append("// --- Struct Definitions ---")
            for s in module.structs:
                lines.append(f"typedef struct {s.name} {s.name};")
            for s in module.structs:
                lines.append(f"struct {s.name} {{")
                for f in s.fields:
                    f_c_type = _gpx_to_c_type(f.type_name, custom_types)
                    lines.append(f"    {f_c_type} {f.name};")
                lines.append(f"}};")
                lines.append("")

        if getattr(module, "unions", None):
            lines.append("// --- Union Definitions ---")
            for u in module.unions:
                lines.append(f"typedef union {u.name} {u.name};")
            for u in module.unions:
                lines.append(f"union {u.name} {{")
                for f in u.fields:
                    f_c_type = _gpx_to_c_type(f.type_name, custom_types)
                    lines.append(f"    {f_c_type} {f.name};")
                lines.append(f"}};")
                lines.append("")

        # Forward declarations for all functions
        lines.append("// --- Function Prototypes ---")
        for func in module.functions:
            if getattr(func, "param_types", None) and len(func.param_types) == len(func.params):
                params_str = ", ".join(f"{_gpx_to_c_type(t, custom_types)} {p}" for p, t in zip(func.params, func.param_types))
            else:
                params_str = ", ".join(f"int64_t {p}" for p in func.params)
            ret_type = "int" if func.name == "main" else _gpx_to_c_type(getattr(func, "return_type", None), custom_types)
            lines.append(f"{ret_type} {func.name}({params_str});")
        lines.append("")

        # Function Definitions
        func_sig_map: Dict[str, tuple[List[str], str]] = dict(BUILTIN_SIGS)
        for func in module.functions:
            func_sig_map[func.name] = (getattr(func, "param_types", None) or [], getattr(func, "return_type", None) or "void")
        for func in module.functions:
            lines.extend(self.generate_function(func, custom_types, field_type_map, func_sig_map))
            lines.append("")

        return "\n".join(lines)

    def generate_function(self, func: IRFunction, custom_types: Optional[Set[str]] = None, field_type_map: Optional[Dict[str, Dict[str, str]]] = None, func_sig_map: Optional[Dict[str, tuple[List[str], str]]] = None) -> List[str]:
        if custom_types is None:
            custom_types = set()
        if field_type_map is None:
            field_type_map = {}
        if func_sig_map is None:
            func_sig_map = {}

        lines: List[str] = []
        if getattr(func, "param_types", None) and len(func.param_types) == len(func.params):
            params_str = ", ".join(f"{_gpx_to_c_type(t, custom_types)} {p}" for p, t in zip(func.params, func.param_types))
        else:
            params_str = ", ".join(f"int64_t {p}" for p in func.params)
        ret_type = "int" if func.name == "main" else _gpx_to_c_type(getattr(func, "return_type", None), custom_types)
        lines.append(f"{ret_type} {func.name}({params_str}) {{")

        # Discover all local variables and temporaries used in the function body
        locals_found: Set[str] = set()
        param_set = set(func.params)

        for instr in func.instructions:
            dest = getattr(instr, "dest", None)
            if dest and dest not in param_set:
                locals_found.add(dest)
            if isinstance(instr, SetFieldIR):
                base_obj = instr.object.split(".")[0]
                if base_obj not in param_set:
                    locals_found.add(base_obj)
            if isinstance(instr, SetIndexIR) and instr.array not in param_set:
                locals_found.add(instr.array)

        # Track variable types (float, string, char, int, struct/union, pointer, array, bool)
        float_vars: Set[str] = set()
        str_vars: Set[str] = set()
        char_vars: Set[str] = set()
        bool_vars: Set[str] = set()
        struct_vars: Dict[str, str] = {}
        ptr_vars: Dict[str, str] = {}
        array_vars: Dict[str, tuple[str, int]] = {}

        if getattr(func, "param_types", None) and len(func.param_types) == len(func.params):
            for p, t in zip(func.params, func.param_types):
                if t.startswith("*"):
                    ptr_vars[p] = _gpx_to_c_type(t, custom_types)
                elif t in ("float", "double"):
                    float_vars.add(p)
                elif t == "string":
                    str_vars.add(p)
                elif t == "char":
                    char_vars.add(p)
                elif t == "bool":
                    bool_vars.add(p)
                elif t in custom_types:
                    struct_vars[p] = t

        if getattr(func, "var_types", None):
            for v, t in func.var_types.items():
                if t == "string":
                    str_vars.add(v)
                elif t == "char":
                    char_vars.add(v)
                elif t == "bool":
                    bool_vars.add(v)
                elif t in ("float", "double"):
                    float_vars.add(v)
                elif t in custom_types:
                    struct_vars[v] = t
                elif t.startswith("*"):
                    ptr_vars[v] = _gpx_to_c_type(t, custom_types)

        loop_count = 0
        changed = True
        while changed and loop_count < 25:
            loop_count += 1
            changed = False
            for instr in func.instructions:
                if isinstance(instr, InitArrayIR):
                    c_elem = _gpx_to_c_type(instr.elem_type, custom_types)
                    if array_vars.get(instr.dest) != (c_elem, instr.size):
                        array_vars[instr.dest] = (c_elem, instr.size)
                        changed = True
                elif isinstance(instr, GetIndexIR):
                    if instr.array in array_vars:
                        elem_c, _ = array_vars[instr.array]
                        if elem_c in ("double", "float") and instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                        elif elem_c == "char" and instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                        elif elem_c in ("const char*", "string") and instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                        elif elem_c.endswith("*") and ptr_vars.get(instr.dest) != elem_c:
                            ptr_vars[instr.dest] = elem_c
                            changed = True
                        elif elem_c in custom_types and instr.dest not in struct_vars:
                            struct_vars[instr.dest] = elem_c
                            changed = True
                    elif instr.array in str_vars and instr.dest not in char_vars:
                        char_vars.add(instr.dest)
                        changed = True
                    elif instr.array in ptr_vars:
                        p_t = ptr_vars[instr.array]
                        if p_t.endswith("*"):
                            base_c = p_t[:-1].strip()
                            if base_c in ("float", "double") and instr.dest not in float_vars:
                                float_vars.add(instr.dest)
                                changed = True
                            elif base_c == "char" and instr.dest not in char_vars:
                                char_vars.add(instr.dest)
                                changed = True
                            elif base_c in ("const char*", "string") and instr.dest not in str_vars:
                                str_vars.add(instr.dest)
                                changed = True
                            elif base_c in custom_types and instr.dest not in struct_vars:
                                struct_vars[instr.dest] = base_c
                                changed = True
                            elif base_c.endswith("*") and ptr_vars.get(instr.dest) != base_c:
                                ptr_vars[instr.dest] = base_c
                                changed = True
                elif isinstance(instr, AddrOfIndexIR):
                    if instr.array in array_vars:
                        elem_c, _ = array_vars[instr.array]
                        ptr_c = f"{elem_c}*"
                        if ptr_vars.get(instr.dest) != ptr_c:
                            ptr_vars[instr.dest] = ptr_c
                            changed = True
                    else:
                        if ptr_vars.get(instr.dest) != "int64_t*":
                            ptr_vars[instr.dest] = "int64_t*"
                            changed = True
                elif isinstance(instr, InitStructIR):
                    if struct_vars.get(instr.dest) != instr.struct_name:
                        struct_vars[instr.dest] = instr.struct_name
                        changed = True
                elif isinstance(instr, SetFieldIR):
                    if instr.object not in struct_vars:
                        matches = [s_name for s_name, fds in field_type_map.items() if instr.field in fds]
                        if len(matches) == 1:
                            struct_vars[instr.object] = matches[0]
                            changed = True
                elif isinstance(instr, GetFieldIR):
                    st_name = struct_vars.get(instr.object)
                    if st_name and st_name in field_type_map:
                        f_type = field_type_map[st_name].get(instr.field)
                        if f_type in ("float", "double") and instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                        elif f_type == "char" and instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                        elif f_type == "string" and instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                        elif f_type and f_type.startswith("*") and instr.dest not in ptr_vars:
                            ptr_vars[instr.dest] = _gpx_to_c_type(f_type, custom_types)
                            changed = True
                        elif f_type in custom_types and instr.dest not in struct_vars:
                            struct_vars[instr.dest] = f_type
                            changed = True
                elif isinstance(instr, AddrOfIR):
                    c_t = "int64_t*"
                    if "." in instr.src:
                        parts = instr.src.split(".")
                        curr_st = struct_vars.get(parts[0])
                        if not curr_st and parts[0] in ptr_vars:
                            p_type = ptr_vars[parts[0]]
                            if p_type.endswith("*"):
                                curr_st = p_type[:-1]
                        for f in parts[1:]:
                            if curr_st and curr_st in field_type_map and f in field_type_map[curr_st]:
                                curr_st = field_type_map[curr_st][f]
                        if curr_st:
                            c_t = f"{curr_st}*"
                    elif instr.src in struct_vars:
                        c_t = f"{struct_vars[instr.src]}*"
                    elif instr.src in float_vars:
                        c_t = "double*"
                    elif instr.src in char_vars:
                        c_t = "char*"
                    elif instr.src in str_vars:
                        c_t = "const char**"
                    elif instr.src in ptr_vars and ptr_vars[instr.src] != "void*":
                        c_t = f"{ptr_vars[instr.src]}*"
                    if ptr_vars.get(instr.dest) != c_t:
                        ptr_vars[instr.dest] = c_t
                        changed = True
                elif isinstance(instr, DerefIR):
                    if instr.ptr in ptr_vars:
                        p_t = ptr_vars[instr.ptr]
                        if p_t.endswith("*"):
                            base_c = p_t[:-1].strip()
                            if base_c in ("float", "double") and instr.dest not in float_vars:
                                float_vars.add(instr.dest)
                                changed = True
                            elif base_c == "char" and instr.dest not in char_vars:
                                char_vars.add(instr.dest)
                                changed = True
                            elif base_c in ("const char*", "string") and instr.dest not in str_vars:
                                str_vars.add(instr.dest)
                                changed = True
                            elif base_c in custom_types and instr.dest not in struct_vars:
                                struct_vars[instr.dest] = base_c
                                changed = True
                            elif base_c.endswith("*") and ptr_vars.get(instr.dest) != base_c:
                                ptr_vars[instr.dest] = base_c
                                changed = True
                elif isinstance(instr, StoreDerefIR):
                    if instr.src in float_vars and instr.ptr not in ptr_vars:
                        ptr_vars[instr.ptr] = "double*"
                        changed = True
                    elif instr.src in char_vars and instr.ptr not in ptr_vars:
                        ptr_vars[instr.ptr] = "char*"
                        changed = True
                    elif instr.src in struct_vars and instr.ptr not in ptr_vars:
                        ptr_vars[instr.ptr] = f"{struct_vars[instr.src]}*"
                        changed = True
                elif isinstance(instr, IndirectGetFieldIR):
                    st_name = None
                    if instr.ptr in ptr_vars:
                        p_t = ptr_vars[instr.ptr]
                        if p_t.endswith("*"):
                            st_name = p_t[:-1].strip()
                    if not st_name:
                        matches = [s_name for s_name, fds in field_type_map.items() if instr.field in fds]
                        if len(matches) == 1:
                            st_name = matches[0]
                            ptr_vars[instr.ptr] = f"{st_name}*"
                            changed = True
                    if st_name and st_name in field_type_map:
                        f_type = field_type_map[st_name].get(instr.field)
                        if f_type in ("float", "double") and instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                        elif f_type == "char" and instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                        elif f_type == "string" and instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                        elif f_type and f_type.startswith("*") and instr.dest not in ptr_vars:
                            ptr_vars[instr.dest] = _gpx_to_c_type(f_type, custom_types)
                            changed = True
                        elif f_type in custom_types and instr.dest not in struct_vars:
                            struct_vars[instr.dest] = f_type
                            changed = True
                elif isinstance(instr, IndirectSetFieldIR):
                    if instr.ptr not in ptr_vars:
                        matches = [s_name for s_name, fds in field_type_map.items() if instr.field in fds]
                        if len(matches) == 1:
                            ptr_vars[instr.ptr] = f"{matches[0]}*"
                            changed = True
                elif isinstance(instr, LoadConst):
                    if instr.value == "null":
                        if instr.dest not in ptr_vars:
                            ptr_vars[instr.dest] = "void*"
                            changed = True
                    elif getattr(instr, "is_char", False):
                        if instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                    elif isinstance(instr.value, bool):
                        if instr.dest not in bool_vars:
                            bool_vars.add(instr.dest)
                            changed = True
                    elif isinstance(instr.value, float):
                        if instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                    elif isinstance(instr.value, str):
                        if instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                elif isinstance(instr, Copy):
                    if instr.src in ptr_vars:
                        if instr.dest not in str_vars:
                            src_t = ptr_vars[instr.src]
                            curr_t = ptr_vars.get(instr.dest)
                            if curr_t != src_t:
                                if curr_t is None or curr_t == "void*":
                                    ptr_vars[instr.dest] = src_t
                                    changed = True
                                elif src_t != "void*":
                                    ptr_vars[instr.dest] = src_t
                                    changed = True
                    elif instr.dest in ptr_vars and instr.src not in ptr_vars and instr.src in locals_found:
                        dest_t = ptr_vars[instr.dest]
                        if dest_t != "void*":
                            ptr_vars[instr.src] = dest_t
                            changed = True
                    elif instr.src in struct_vars and instr.dest not in struct_vars:
                        struct_vars[instr.dest] = struct_vars[instr.src]
                        changed = True
                    elif instr.src in char_vars and instr.dest not in char_vars:
                        char_vars.add(instr.dest)
                        changed = True
                    elif instr.src in bool_vars and instr.dest not in bool_vars:
                        bool_vars.add(instr.dest)
                        changed = True
                    elif instr.src in float_vars and instr.dest not in float_vars:
                        float_vars.add(instr.dest)
                        changed = True
                    elif instr.src in str_vars and instr.dest not in str_vars:
                        str_vars.add(instr.dest)
                        changed = True
                elif isinstance(instr, BinOpIR):
                    if instr.op == "+" and (instr.left in str_vars or instr.right in str_vars):
                        if instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                    elif (instr.left in float_vars or instr.right in float_vars) and instr.dest not in float_vars:
                        float_vars.add(instr.dest)
                        changed = True
                elif isinstance(instr, UnaryOpIR):
                    if instr.src in float_vars and instr.dest not in float_vars:
                        float_vars.add(instr.dest)
                        changed = True
                elif isinstance(instr, CastIR):
                    target_c = _gpx_to_c_type(instr.target_type, custom_types)
                    if target_c.startswith("*") or target_c == "void*":
                        if ptr_vars.get(instr.dest) != target_c:
                            ptr_vars[instr.dest] = target_c
                            changed = True
                    elif target_c in ("double", "float"):
                        if instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                    elif target_c == "char":
                        if instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                    elif target_c == "bool":
                        if instr.dest not in bool_vars:
                            bool_vars.add(instr.dest)
                            changed = True
                    elif target_c == "const char*":
                        if instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                    elif target_c in custom_types:
                        if instr.dest not in struct_vars:
                            struct_vars[instr.dest] = target_c
                            changed = True
                elif isinstance(instr, CallIR):
                    if instr.callee in func_sig_map and instr.dest:
                        p_t, r_t = func_sig_map[instr.callee]
                        if r_t and r_t.startswith("*"):
                            c_ptr = _gpx_to_c_type(r_t, custom_types)
                            if ptr_vars.get(instr.dest) != c_ptr:
                                ptr_vars[instr.dest] = c_ptr
                                changed = True
                        elif r_t in ("float", "double") and instr.dest not in float_vars:
                            float_vars.add(instr.dest)
                            changed = True
                        elif r_t == "char" and instr.dest not in char_vars:
                            char_vars.add(instr.dest)
                            changed = True
                        elif r_t == "bool" and instr.dest not in bool_vars:
                            bool_vars.add(instr.dest)
                            changed = True
                        elif r_t == "string" and instr.dest not in str_vars:
                            str_vars.add(instr.dest)
                            changed = True
                        elif r_t in custom_types and instr.dest not in struct_vars:
                            struct_vars[instr.dest] = r_t
                            changed = True

        array_locals = {v: array_vars[v] for v in locals_found if v in array_vars}
        struct_locals = {v: struct_vars[v] for v in locals_found if v in struct_vars and v not in array_locals}
        ptr_locals = {v: ptr_vars[v] for v in locals_found if v in ptr_vars and v not in struct_locals and v not in array_locals}
        char_locals = sorted([v for v in locals_found if v in char_vars and v not in struct_locals and v not in ptr_locals and v not in array_locals])
        bool_locals = sorted([v for v in locals_found if v in bool_vars and v not in str_vars and v not in char_vars and v not in float_vars and v not in struct_locals and v not in ptr_locals and v not in array_locals])
        flt_locals = sorted([v for v in locals_found if v in float_vars and v not in bool_vars and v not in char_vars and v not in struct_locals and v not in ptr_locals and v not in array_locals])
        str_locals = sorted([v for v in locals_found if v in str_vars and v not in bool_vars and v not in char_vars and v not in float_vars and v not in struct_locals and v not in ptr_locals and v not in array_locals])
        int_locals = sorted([v for v in locals_found if v not in float_vars and v not in bool_vars and v not in str_vars and v not in char_vars and v not in struct_locals and v not in ptr_locals and v not in array_locals])

        for v, (elem_c, size) in sorted(array_locals.items()):
            lines.append(f"    {elem_c} {v}[{size}] = {{0}};")
        for v, s_type in sorted(struct_locals.items()):
            lines.append(f"    {s_type} {v} = {{0}};")
        for v, p_type in sorted(ptr_locals.items()):
            lines.append(f"    {p_type} {v} = NULL;")
        if int_locals:
            lines.append(f"    int64_t {', '.join(f'{v} = 0' for v in int_locals)};")
        if bool_locals:
            lines.append(f"    bool {', '.join(f'{v} = false' for v in bool_locals)};")
        if flt_locals:
            lines.append(f"    double {', '.join(f'{v} = 0.0' for v in flt_locals)};")
        if char_locals:
            lines.append(f"    char {', '.join(f'{v} = 0' for v in char_locals)};")
        for v in str_locals:
            lines.append(f"    const char* {v} = NULL;")

        call_args: List[str] = []

        for instr in func.instructions:
            if isinstance(instr, Label):
                lines.append(f"{instr.name}:")

            elif isinstance(instr, LoadConst):
                if instr.value == "null":
                    val_str = "NULL"
                elif isinstance(instr.value, bool):
                    val_str = "true" if instr.value else "false"
                elif getattr(instr, "is_char", False):
                    esc = _escape_c_char(str(instr.value))
                    val_str = f"'{esc}'"
                elif isinstance(instr.value, str):
                    esc = _escape_c_string(str(instr.value))
                    val_str = f'"{esc}"'
                elif isinstance(instr.value, float):
                    val_str = f"{instr.value}"
                else:
                    val_str = str(instr.value)
                lines.append(f"    {instr.dest} = {val_str};")

            elif isinstance(instr, Copy):
                if instr.dest in array_vars and instr.src in array_vars:
                    lines.append(f"    memcpy({instr.dest}, {instr.src}, sizeof({instr.dest}));")
                else:
                    lines.append(f"    {instr.dest} = {instr.src};")

            elif isinstance(instr, CastIR):
                target_c = _gpx_to_c_type(instr.target_type, custom_types)
                lines.append(f"    {instr.dest} = ({target_c})({instr.src});")

            elif isinstance(instr, InitArrayIR):
                lines.append(f"    memset({instr.dest}, 0, sizeof({instr.dest}));")

            elif isinstance(instr, GetIndexIR):
                lines.append(f"    {instr.dest} = {instr.array}[{instr.index}];")

            elif isinstance(instr, SetIndexIR):
                lines.append(f"    {instr.array}[{instr.index}] = {instr.src};")

            elif isinstance(instr, AddrOfIndexIR):
                lines.append(f"    {instr.dest} = &{instr.array}[{instr.index}];")

            elif isinstance(instr, InitStructIR):
                lines.append(f"    memset(&{instr.dest}, 0, sizeof({instr.dest}));")

            elif isinstance(instr, AddrOfIR):
                src_expr = instr.src
                if "." in src_expr:
                    parts = src_expr.split(".")
                    if parts[0] in ptr_vars:
                        src_expr = f"{parts[0]}->" + ".".join(parts[1:])
                lines.append(f"    {instr.dest} = &{src_expr};")

            elif isinstance(instr, DerefIR):
                lines.append(f"    {instr.dest} = *{instr.ptr};")

            elif isinstance(instr, StoreDerefIR):
                lines.append(f"    *{instr.ptr} = {instr.src};")

            elif isinstance(instr, IndirectGetFieldIR):
                lines.append(f"    {instr.dest} = {instr.ptr}->{instr.field};")

            elif isinstance(instr, IndirectSetFieldIR):
                lines.append(f"    {instr.ptr}->{instr.field} = {instr.src};")

            elif isinstance(instr, GetFieldIR):
                obj_expr = instr.object
                if "." in obj_expr:
                    parts = obj_expr.split(".")
                    if parts[0] in ptr_vars:
                        lines.append(f"    {instr.dest} = {parts[0]}->{'.'.join(parts[1:])}.{instr.field};")
                    else:
                        lines.append(f"    {instr.dest} = {instr.object}.{instr.field};")
                elif obj_expr in ptr_vars:
                    lines.append(f"    {instr.dest} = {instr.object}->{instr.field};")
                else:
                    lines.append(f"    {instr.dest} = {instr.object}.{instr.field};")

            elif isinstance(instr, SetFieldIR):
                obj_expr = instr.object
                if "." in obj_expr:
                    parts = obj_expr.split(".")
                    if parts[0] in ptr_vars:
                        lines.append(f"    {parts[0]}->{'.'.join(parts[1:])}.{instr.field} = {instr.src};")
                    else:
                        lines.append(f"    {instr.object}.{instr.field} = {instr.src};")
                elif obj_expr in ptr_vars:
                    lines.append(f"    {instr.object}->{instr.field} = {instr.src};")
                else:
                    lines.append(f"    {instr.object}.{instr.field} = {instr.src};")

            elif isinstance(instr, BinOpIR):
                if instr.left in str_vars or instr.right in str_vars:
                    if instr.op == "+":
                        lines.append(f"    {instr.dest} = gpx_str_concat({instr.left}, {instr.right});")
                    elif instr.op == "==":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) == 0);")
                    elif instr.op == "!=":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) != 0);")
                    elif instr.op == "<":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) < 0);")
                    elif instr.op == "<=":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) <= 0);")
                    elif instr.op == ">":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) > 0);")
                    elif instr.op == ">=":
                        lines.append(f"    {instr.dest} = (gpx_str_cmp({instr.left}, {instr.right}) >= 0);")
                    else:
                        lines.append(f"    {instr.dest} = ({instr.left} {instr.op} {instr.right});")
                else:
                    lines.append(f"    {instr.dest} = ({instr.left} {instr.op} {instr.right});")

            elif isinstance(instr, UnaryOpIR):
                lines.append(f"    {instr.dest} = ({instr.op}{instr.src});")

            elif isinstance(instr, Jump):
                lines.append(f"    goto {instr.target};")

            elif isinstance(instr, JumpIfFalse):
                lines.append(f"    if (!{instr.condition}) goto {instr.target};")

            elif isinstance(instr, JumpIfTrue):
                lines.append(f"    if ({instr.condition}) goto {instr.target};")

            elif isinstance(instr, ParamIR):
                call_args.append(instr.arg)

            elif isinstance(instr, CallIR):
                passed = call_args[-instr.num_args:] if instr.num_args > 0 else []
                if instr.num_args > 0:
                    del call_args[-instr.num_args:]

                args_str = ", ".join(passed)
                if instr.callee == "print":
                    if not passed:
                        lines.append('    printf("\\n");')
                    else:
                        for idx, arg_name in enumerate(passed):
                            sep = " " if idx < len(passed) - 1 else "\\n"
                            if arg_name in ptr_vars:
                                lines.append(f'    printf("%p{sep}", (void*)({arg_name}));')
                            elif arg_name in char_vars:
                                lines.append(f'    printf("%c{sep}", {arg_name});')
                            elif arg_name in bool_vars:
                                lines.append(f'    printf("%s{sep}", ({arg_name}) ? "true" : "false");')
                            elif arg_name in float_vars:
                                lines.append(f'    printf("%g{sep}", {arg_name});')
                            elif arg_name in str_vars:
                                lines.append(f'    printf("%s{sep}", ({arg_name}) ? ({arg_name}) : "(null)");')
                            else:
                                lines.append(f'    printf("%lld{sep}", (long long)({arg_name}));')
                    if instr.dest:
                        lines.append(f"    {instr.dest} = 0;")
                elif instr.callee == "printf":
                    lines.append(f"    gpx_printf({args_str});")
                    if instr.dest:
                        lines.append(f"    {instr.dest} = 0;")
                else:
                    c_callee = BUILTIN_C_MAPPING.get(instr.callee, instr.callee)
                    is_void = False
                    if instr.callee in func_sig_map:
                        _, callee_ret = func_sig_map[instr.callee]
                        if callee_ret == "void":
                            is_void = True
                    elif instr.callee in (
                        "GPIO_write_pin", "on_LED", "off_LED", "on_LED_RGB", "off_LED_RGB",
                        "udelay", "timer_put_delay", "PWMC_init", "PWMC_Set_Period",
                        "PWMC_Set_OnOffTime", "PWMC_Enable", "PWMC_Disable", "uart_init",
                        "uart_putchar", "uart_write_string", "i2c_initialize", "SPI_init",
                        "free", "exit"
                    ):
                        is_void = True
                    if is_void:
                        lines.append(f"    {c_callee}({args_str});")
                        if instr.dest:
                            lines.append(f"    {instr.dest} = 0;")
                    elif instr.dest:
                        if instr.callee in ("malloc", "calloc", "realloc") and instr.dest in ptr_vars:
                            lines.append(f"    {instr.dest} = ({ptr_vars[instr.dest]}){c_callee}({args_str});")
                        else:
                            lines.append(f"    {instr.dest} = {c_callee}({args_str});")
                    else:
                        lines.append(f"    {c_callee}({args_str});")

            elif isinstance(instr, ReturnIR):
                if func.name == "main":
                    if instr.value:
                        if instr.value in float_vars:
                            lines.append(f'    printf("%g\\n", (double)({instr.value}));')
                        else:
                            lines.append(f'    printf("%lld\\n", (long long)({instr.value}));')
                    lines.append("    return 0;")
                else:
                    if instr.value:
                        lines.append(f"    return {instr.value};")
                    elif ret_type == "void":
                        lines.append("    return;")
                    else:
                        lines.append("    return 0;")

        lines.append("}")
        return lines

    @staticmethod
    def detect_c_compiler() -> Optional[str]:
        """Detect available C compiler on host platform ($CC, clang, gcc, or cc)."""
        import os
        import shutil
        env_cc = os.environ.get("CC")
        if env_cc and shutil.which(env_cc):
            return env_cc
        for candidate in ("clang", "gcc", "cc"):
            if shutil.which(candidate):
                return candidate
        return None

    @staticmethod
    def detect_riscv_toolchain() -> Dict[str, Optional[Path]]:
        """Locate RISC-V GCC cross-compiler, objcopy, and VEGA SDK paths."""
        import os
        import shutil
        result = {
            "gcc": None,
            "objcopy": None,
            "sdk": None,
        }

        # 1. Search candidate directories
        candidates = []
        if os.environ.get("VEGA_TOOLS"):
            candidates.append(Path(os.environ["VEGA_TOOLS"]) / "bin")
        if os.environ.get("VEGA_SDK"):
            result["sdk"] = Path(os.environ["VEGA_SDK"])

        # Check relative to cwd and compiler file
        cur = Path.cwd()
        for p in [cur, cur.parent, cur.parent.parent, cur.parent.parent.parent, Path(__file__).resolve().parent.parent.parent]:
            t_bin = p / "vega-tools-windows" / "bin"
            if t_bin.exists():
                candidates.append(t_bin)
            sdk_dir = p / "vega-sdk"
            if not result["sdk"] and sdk_dir.exists():
                result["sdk"] = sdk_dir

        for d in candidates:
            if not result["gcc"]:
                for gcc_name in ("riscv64-vega-elf-gcc.exe", "riscv64-vega-elf-gcc", "riscv32-unknown-elf-gcc.exe", "riscv32-unknown-elf-gcc"):
                    g = d / gcc_name
                    if g.exists():
                        result["gcc"] = g
                        break
            if not result["objcopy"]:
                for obj_name in ("riscv64-vega-elf-objcopy.exe", "riscv64-vega-elf-objcopy", "riscv32-unknown-elf-objcopy.exe", "riscv32-unknown-elf-objcopy"):
                    o = d / obj_name
                    if o.exists():
                        result["objcopy"] = o
                        break
            if result["gcc"] and result["objcopy"]:
                break

        # 2. Check PATH if not found in candidate folders
        if not result["gcc"]:
            for name in ("riscv64-vega-elf-gcc", "riscv32-unknown-elf-gcc", "riscv64-unknown-elf-gcc"):
                found = shutil.which(name)
                if found:
                    result["gcc"] = Path(found)
                    break
        if not result["objcopy"]:
            for name in ("riscv64-vega-elf-objcopy", "riscv32-unknown-elf-objcopy", "riscv64-unknown-elf-objcopy"):
                found = shutil.which(name)
                if found:
                    result["objcopy"] = Path(found)
                    break

        return result

    @staticmethod
    def compile_riscv_baremetal(c_source_path: Path, output_bin_path: Path, include_dirs: Optional[List[Path]] = None) -> subprocess.CompletedProcess:
        """Compile generated C99 source to bare-metal RISC-V ELF, BIN, or HEX image."""
        toolchain = CCodeGen.detect_riscv_toolchain()
        gcc = toolchain["gcc"]
        objcopy = toolchain["objcopy"]
        sdk = toolchain["sdk"]

        if not gcc:
            return subprocess.CompletedProcess(
                args=[],
                returncode=127,
                stdout="",
                stderr="RISC-V cross-compiler (riscv64-vega-elf-gcc or riscv32-unknown-elf-gcc) not found in PATH or vega-tools-windows. Please install the VEGA RISC-V toolchain to build .bin/.elf/.hex targets."
            )

        suffix = output_bin_path.suffix.lower()
        needs_objcopy = suffix in (".bin", ".hex")
        elf_target = output_bin_path.with_suffix(".elf") if needs_objcopy else output_bin_path

        cmd = [
            str(gcc),
            "-march=rv32im", "-mabi=ilp32", "-mcmodel=medany",
            "-fno-builtin-printf", "-fno-builtin-puts", "-fdata-sections", "-ffunction-sections",
            "-DBARE_METAL",
            "-nostartfiles",
        ]

        if sdk and (sdk / "bsp" / "include").exists():
            cmd.append("-I" + str(sdk / "bsp" / "include"))
        if sdk and (sdk / "bsp" / "common" / "mbl.lds").exists():
            cmd.append("-T" + str(sdk / "bsp" / "common" / "mbl.lds"))
        if sdk and (sdk / "bsp").exists():
            cmd.append("-L" + str(sdk / "bsp"))

        if include_dirs:
            for inc in include_dirs:
                cmd.append("-I" + str(inc))

        cmd.extend([
            "-Wl,--gc-sections",
            str(c_source_path),
            "-Wl,--start-group", "-lvega", "-lc", "-lgcc", "-lm", "-Wl,--end-group",
            "-o", str(elf_target)
        ])

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            return res

        # Run objcopy if user asked for .bin or .hex
        if needs_objcopy:
            if not objcopy:
                return subprocess.CompletedProcess(
                    args=[],
                    returncode=127,
                    stdout="",
                    stderr=f"ELF compiled ({elf_target}), but objcopy not found to generate {suffix} binary."
                )
            fmt = "binary" if suffix == ".bin" else "ihex"
            res_obj = subprocess.run([str(objcopy), "-O", fmt, str(elf_target), str(output_bin_path)], capture_output=True, text=True)
            return res_obj

        return res

    @staticmethod
    def compile_to_binary(c_source_path: Path, output_bin_path: Path) -> subprocess.CompletedProcess:
        """Compile generated C99 source to native machine binary across Windows, Linux, and macOS."""
        import sys
        cc = CCodeGen.detect_c_compiler()
        if not cc:
            return subprocess.CompletedProcess(
                args=[],
                returncode=127,
                stdout="",
                stderr="No C compiler found in PATH (searched $CC, clang, gcc, cc). Please install GCC or Clang."
            )
        cmd = [cc, "-O2", str(c_source_path), "-o", str(output_bin_path)]
        if sys.platform != "win32":
            cmd.append("-lm")  # Link standard math library on Linux and macOS
        else:
            cmd.append("-lwinmm")  # Link multimedia library for sound on Windows
        return subprocess.run(cmd, capture_output=True, text=True)

    @staticmethod
    def compile_with_gcc(c_source_path: Path, output_exe_path: Path) -> subprocess.CompletedProcess:
        """Backward-compatibility alias pointing to universal compile_to_binary."""
        return CCodeGen.compile_to_binary(c_source_path, output_exe_path)
