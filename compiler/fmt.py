"""
GPX Code Formatter (compiler/fmt.py)
Automated canonical indentation, operator spacing, and syntax structure alignment.
"""

from __future__ import annotations
import re
from pathlib import Path
from typing import List, Optional


class GPXFormatter:
    """Canonical source code formatter for GPX programs."""

    INDENT_STR = "    "  # 4 spaces

    @classmethod
    def format_source(cls, source: str) -> str:
        lines = source.splitlines()
        formatted_lines: List[str] = []
        indent_level = 0
        in_multiline_comment = False

        for raw_line in lines:
            line = raw_line.strip()

            # Handle empty lines
            if not line:
                # Avoid consecutive multiple empty lines
                if formatted_lines and formatted_lines[-1] != "":
                    formatted_lines.append("")
                continue

            # Multi-line comment preservation
            if "/*" in line and "*/" not in line:
                in_multiline_comment = True
                formatted_lines.append((cls.INDENT_STR * indent_level) + line)
                continue
            if in_multiline_comment:
                if "*/" in line:
                    in_multiline_comment = False
                formatted_lines.append((cls.INDENT_STR * indent_level) + line)
                continue

            # Check for leading closing braces on current line to dedent before printing
            closing_count = line.count("}") - line.count("{")
            leading_closings = 0
            temp_line = line
            while temp_line.startswith("}"):
                leading_closings += 1
                temp_line = temp_line[1:].strip()

            if leading_closings > 0:
                current_indent = max(0, indent_level - leading_closings)
            elif line.startswith("case ") or line.startswith("default:"):
                current_indent = max(0, indent_level - 1)
            else:
                current_indent = indent_level

            formatted_text = cls._format_line_tokens(line)
            formatted_lines.append((cls.INDENT_STR * current_indent) + formatted_text)

            # Update indent level for subsequent lines
            # Net opening braces count
            net_braces = line.count("{") - line.count("}")
            indent_level = max(0, indent_level + net_braces)

        result = "\n".join(formatted_lines).strip() + "\n"
        return result

    @classmethod
    def _format_line_tokens(cls, line: str) -> str:
        # Do not format string literals or comments aggressively
        # Split line by string literals and comments
        if line.startswith("//") or line.startswith("#"):
            return line

        # Split out inline comment if present
        comment = ""
        if "//" in line:
            parts = line.split("//", 1)
            # Ensure // wasn't inside a string
            if parts[0].count('"') % 2 == 0:
                line = parts[0].rstrip()
                comment = " // " + parts[1].strip()

        # Token spacing normalization for code segment
        # 1. Spacing after commas: ',' -> ', '
        line = re.sub(r',\s*', ', ', line)

        # 2. Spacing around binary operators (avoid messing with pointer '*' or negative '-')
        # ==, !=, <=, >=, &&, ||, ->, +=, -=, *=, /=
        ops = [r'==', r'!=', r'<=', r'>=', r'&&', r'\|\|', r'\+=', r'-=', r'\*=', r'/=']
        for op in ops:
            clean_op = op.replace("\\", "")
            line = re.sub(r'\s*' + op + r'\s*', f' {clean_op} ', line)

        # 3. Arrow -> operator
        line = re.sub(r'\s*->\s*', ' -> ', line)

        # 4. Spacing around assignment '=' (not inside ==, <=, >=, !=)
        line = re.sub(r'(?<![!=<>\+\-\*/%])\s*=\s*(?![=])', ' = ', line)

        # 5. Spacing around '+', '-', '*', '/', '%' when used as binary operators
        line = re.sub(r'\s*\+\s*', ' + ', line)
        line = re.sub(r'([a-zA-Z0-9_\)\]])\s*([\*/%\-])\s*([a-zA-Z0-9_\(\[])', r'\1 \2 \3', line)

        # 6. Spacing around ':' for type annotation (e.g. 'x: int' or 'acc: *Account')
        line = re.sub(r'(?<![:])\s*:\s*(?![:])', ': ', line)

        # 7. Normalize 'fn (' or 'fn(' -> 'fn ('
        line = re.sub(r'\bfn\s*\(', 'fn (', line)

        # 8. Normalize space before '{'
        line = re.sub(r'\s*\{\s*$', ' {', line)

        # 9. Normalize control flow parens/braces: 'if (x)' or 'if x {'
        line = re.sub(r'\bif\s+', 'if ', line)
        line = re.sub(r'\bwhile\s+', 'while ', line)
        line = re.sub(r'\bfor\s+', 'for ', line)

        # Clean multiple spaces outside strings
        line = re.sub(r'[ \t]+', ' ', line)

        # Re-attach comment
        return line + comment

    @classmethod
    def format_file(cls, path: Path, in_place: bool = True, check_only: bool = False) -> bool:
        if not path.is_file():
            raise FileNotFoundError(f"Source file not found: {path}")

        original = path.read_text(encoding="utf-8")
        formatted = cls.format_source(original)

        is_clean = (original == formatted)
        if check_only:
            return is_clean

        if in_place and not is_clean:
            path.write_text(formatted, encoding="utf-8")
            print(f"[FORMATTED] {path.name}")
        elif is_clean:
            print(f"[UNCHANGED] {path.name}")

        return is_clean
