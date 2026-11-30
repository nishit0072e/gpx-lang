"""
GPX Preprocessor & Include Resolution System.
Handles #include <header> and #include "header" directives for standard and user libraries.
"""

import sys
import os
import re
from pathlib import Path
from typing import List, Optional, Set, Union


class PreprocessorError(Exception):
    def __init__(self, message: str, file: Optional[str] = None, line: Optional[int] = None):
        loc = f"{file}:{line}: " if (file and line) else (f"Line {line}: " if line else "")
        super().__init__(f"Preprocessor Error: {loc}{message}")
        self.message = message
        self.file = file
        self.line = line


# Matches:
#   #include <header>
#   #include "header"
#   include <header>;
#   include "header";
INCLUDE_PATTERN = re.compile(
    r'^[ \t]*#?[ \t]*include[ \t]*([<"])([^>"\r\n]+)([>"])[ \t]*;?[ \t]*$',
    re.MULTILINE
)


PRAGMA_PATTERN = re.compile(
    r'^[ \t]*#[ \t]*pragma\b.*$',
    re.IGNORECASE
)


class Preprocessor:
    def __init__(self, search_paths: Optional[List[Union[str, Path]]] = None):
        self.search_paths: List[Path] = []
        if search_paths:
            for p in search_paths:
                self.search_paths.append(Path(p).resolve())

        # Environment variable override
        env_inc = os.environ.get("GPX_INCLUDE_PATH")
        if env_inc:
            for p in env_inc.split(os.pathsep):
                if p.strip():
                    p_path = Path(p.strip()).resolve()
                    if p_path.exists() and p_path not in self.search_paths:
                        self.search_paths.append(p_path)

        # Always include project standard library locations
        pkg_root = Path(__file__).resolve().parent
        repo_root = pkg_root.parent
        exe_dir = Path(sys.executable).resolve().parent
        default_includes = [
            pkg_root / "include",
            repo_root / "include",
            repo_root / "lib",
            repo_root / "vega-sdk-gpx" / "include",
            repo_root / "vega-sdk" / "include",
            exe_dir / "include",
            exe_dir / "lib",
            Path.cwd() / "include",
            Path.cwd() / "lib",
            Path.cwd() / "vega-sdk-gpx" / "include",
        ]
        for inc in default_includes:
            if inc.exists() and inc not in self.search_paths:
                self.search_paths.append(inc)

    def resolve_include(self, target: str, is_system: bool, current_dir: Optional[Path]) -> Optional[Path]:
        """Resolve header target to an existing file path."""
        candidates = [target]
        if not target.endswith(".gpx"):
            candidates.append(f"{target}.gpx")

        # 1. If quoted include (#include "foo"), check current directory first
        if not is_system and current_dir:
            for cand in candidates:
                p = (current_dir / cand).resolve()
                if p.is_file():
                    return p

        # 2. Check standard search paths
        for sp in self.search_paths:
            for cand in candidates:
                p = (sp / cand).resolve()
                if p.is_file():
                    return p

        # 3. Fallback: check current directory even if written with <...>
        if current_dir:
            for cand in candidates:
                p = (current_dir / cand).resolve()
                if p.is_file():
                    return p

        return None

    def process(
        self,
        source_code: str,
        source_file: Optional[Union[str, Path]] = None,
        visited: Optional[Set[Path]] = None
    ) -> str:
        """
        Recursively process #include directives in source_code.
        Tracks visited canonical paths to prevent duplicate or circular inclusions (like #pragma once).
        """
        if visited is None:
            visited = set()

        curr_path = Path(source_file).resolve() if source_file else None
        curr_dir = curr_path.parent if curr_path else Path.cwd()
        if curr_path:
            visited.add(curr_path)

        lines = source_code.splitlines()
        output_lines: List[str] = []

        for line_num, line in enumerate(lines, start=1):
            if PRAGMA_PATTERN.match(line):
                output_lines.append(f"// [Processed directive: {line.strip()}]")
                continue

            match = INCLUDE_PATTERN.match(line)
            if not match:
                output_lines.append(line)
                continue

            quote_open = match.group(1)
            raw_target = match.group(2).strip()
            is_system = (quote_open == '<')

            resolved = self.resolve_include(raw_target, is_system, curr_dir)
            if not resolved:
                raise PreprocessorError(
                    f"Cannot find header file '{raw_target}'. Searched paths:\n" +
                    "\n".join(f"  - {p}" for p in ([curr_dir] + self.search_paths)),
                    file=str(curr_path) if curr_path else "<source>",
                    line=line_num
                )

            # Prevent duplicate inclusion of already processed headers
            if resolved in visited:
                output_lines.append(f"// [Header already included: {resolved.name}]")
                continue

            visited.add(resolved)
            try:
                header_content = resolved.read_text(encoding="utf-8")
            except Exception as e:
                raise PreprocessorError(
                    f"Failed to read included file '{resolved}': {e}",
                    file=str(curr_path) if curr_path else "<source>",
                    line=line_num
                )

            # Recursively process includes in the included file
            processed_header = self.process(
                header_content,
                source_file=resolved,
                visited=visited
            )
            output_lines.append(f"// --- Begin Header: {resolved.name} ---")
            output_lines.append(processed_header)
            output_lines.append(f"// --- End Header: {resolved.name} ---")

        return "\n".join(output_lines)
