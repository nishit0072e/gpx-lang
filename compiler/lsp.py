"""
Language Server Protocol (LSP) Server for GPX (Guided Programming eXperience).

Provides real-time IDE capabilities over JSON-RPC (stdio):
- Document diagnostics (syntax errors, semantic errors, type mismatches)
- Autocompletion (keywords, builtins, types, friendly syntax, standard library modules)
- Hover documentation (type information, builtin docstrings, signatures)
- Formatting / normalization triggers
"""

import sys
import json
from typing import Dict, Any, List, Optional
from compiler.preprocessor import Preprocessor, PreprocessorError
from compiler.lexer import Lexer, LexerError
from compiler.parser import Parser, ParserError
from compiler.semantic import SemanticAnalyzer, SemanticError


COMPLETION_ITEMS = [
    # Friendly & Standard Keywords
    {"label": "let", "kind": 14, "detail": "Variable declaration", "insertText": "let ${1:name} = ${2:value}"},
    {"label": "fn", "kind": 3, "detail": "Function declaration", "insertText": "fn ${1:name}(${2:params}) -> ${3:void} {\n\t${0}\n}"},
    {"label": "repeat", "kind": 15, "detail": "Friendly repeat loop", "insertText": "repeat ${1:count} {\n\t${0}\n}"},
    {"label": "when", "kind": 15, "detail": "Friendly switch / pattern match", "insertText": "when ${1:value} {\n\tcase ${2:1}:\n\t\t${0}\n\t\tbreak\n\tdefault:\n\t\tbreak\n}"},
    {"label": "print", "kind": 3, "detail": "print(values...) - Variadic space-separated output", "insertText": "print(${1:\"Hello\", name})"},
    {"label": "printf", "kind": 3, "detail": "printf(fmt, ...) - Formatted output", "insertText": "printf(\"${1:%s\\n}\", ${2:str})"},
    {"label": "and", "kind": 14, "detail": "Logical AND (&&)", "insertText": "and "},
    {"label": "or", "kind": 14, "detail": "Logical OR (||)", "insertText": "or "},
    {"label": "not", "kind": 14, "detail": "Logical NOT (!)", "insertText": "not "},
    {"label": "if", "kind": 15, "detail": "If conditional", "insertText": "if ${1:condition} {\n\t${0}\n}"},
    {"label": "else", "kind": 15, "detail": "Else block", "insertText": "else {\n\t${0}\n}"},
    {"label": "while", "kind": 15, "detail": "While loop", "insertText": "while ${1:condition} {\n\t${0}\n}"},
    {"label": "for", "kind": 15, "detail": "For loop", "insertText": "for ${1:item} in ${2:0}..${3:10} {\n\t${0}\n}"},
    {"label": "struct", "kind": 7, "detail": "Structure definition", "insertText": "struct ${1:Point} {\n\tx: int;\n\ty: int;\n}"},
    {"label": "enum", "kind": 13, "detail": "Enum definition", "insertText": "enum ${1:Color} {\n\t${2:Red},\n\t${3:Green},\n\t${4:Blue}\n}"},

    # Standard Library Modules
    {"label": "#include <draw.gpx>", "kind": 9, "detail": "2D Turtle & Canvas Graphics", "insertText": "#include <draw.gpx>"},
    {"label": "#include <math.gpx>", "kind": 9, "detail": "Standard Mathematics Library", "insertText": "#include <math.gpx>"},
    {"label": "#include <string.gpx>", "kind": 9, "detail": "String Operations Library", "insertText": "#include <string.gpx>"},
    {"label": "#include <io.gpx>", "kind": 9, "detail": "File I/O and Streams Library", "insertText": "#include <io.gpx>"},
    {"label": "#include <memory.gpx>", "kind": 9, "detail": "Dynamic Memory Allocation", "insertText": "#include <memory.gpx>"},

    # 2D Turtle & Canvas Graphics Functions (<draw.gpx>)
    {"label": "draw_init", "kind": 3, "detail": "draw_init(width, height) - Initialize 2D canvas", "insertText": "draw_init(${1:300}, ${2:300})"},
    {"label": "draw_clear", "kind": 3, "detail": "draw_clear(r, g, b) - Clear canvas with color", "insertText": "draw_clear(${1:255}, ${2:255}, ${3:255})"},
    {"label": "draw_set_pen", "kind": 3, "detail": "draw_set_pen(r, g, b, size) - Set pen color and width", "insertText": "draw_set_pen(${1:0}, ${2:0}, ${3:0}, ${4:1})"},
    {"label": "draw_forward", "kind": 3, "detail": "draw_forward(distance) - Move turtle forward", "insertText": "draw_forward(${1:50.0})"},
    {"label": "draw_backward", "kind": 3, "detail": "draw_backward(distance) - Move turtle backward", "insertText": "draw_backward(${1:50.0})"},
    {"label": "draw_left", "kind": 3, "detail": "draw_left(degrees) - Turn turtle left", "insertText": "draw_left(${1:90.0})"},
    {"label": "draw_right", "kind": 3, "detail": "draw_right(degrees) - Turn turtle right", "insertText": "draw_right(${1:90.0})"},
    {"label": "draw_goto", "kind": 3, "detail": "draw_goto(x, y) - Move turtle directly to coordinates", "insertText": "draw_goto(${1:100.0}, ${2:100.0})"},
    {"label": "draw_pen_up", "kind": 3, "detail": "draw_pen_up() - Lift pen to move without drawing", "insertText": "draw_pen_up()"},
    {"label": "draw_pen_down", "kind": 3, "detail": "draw_pen_down() - Lower pen to draw", "insertText": "draw_pen_down()"},
    {"label": "draw_circle", "kind": 3, "detail": "draw_circle(cx, cy, radius, fill) - Draw circle", "insertText": "draw_circle(${1:cx}, ${2:cy}, ${3:rad}, ${4:1})"},
    {"label": "draw_rect", "kind": 3, "detail": "draw_rect(x, y, w, h, fill) - Draw rectangle", "insertText": "draw_rect(${1:x}, ${2:y}, ${3:w}, ${4:h}, ${5:0})"},
    {"label": "draw_render_ppm", "kind": 3, "detail": "draw_render_ppm(filepath) - Save canvas to PPM image", "insertText": "draw_render_ppm(\"${1:output.ppm}\")"},
    {"label": "draw_render_svg", "kind": 3, "detail": "draw_render_svg(filepath) - Save vector diagram to SVG", "insertText": "draw_render_svg(\"${1:output.svg}\")"},
]

HOVER_DOCS = {
    "repeat": "**repeat loop**\n\nRuns a block of code a specified number of times without counter setup:\n```gpx\nrepeat 4 {\n    draw_forward(50.0)\n    draw_right(90.0)\n}\n```",
    "print": "**print(args...)**\n\nBuilt-in variadic print function. Prints all arguments space-separated with a newline:\n```gpx\nprint(\"Hero:\", name, \"Score:\", score)\n```",
    "when": "**when statement**\n\nFriendly pattern matching / switch-case construct:\n```gpx\nwhen score {\n    case 100: print(\"Perfect!\")\n    default:  print(\"Great job!\")\n}\n```",
    "draw_forward": "**draw_forward(distance: double)**\n\n`<draw.gpx>` Moves the drawing turtle forward by the given distance in pixels.",
    "draw_right": "**draw_right(angle: double)**\n\n`<draw.gpx>` Turns the turtle clockwise by the specified degrees.",
    "draw_left": "**draw_left(angle: double)**\n\n`<draw.gpx>` Turns the turtle counter-clockwise by the specified degrees.",
}


class GPXLanguageServer:
    def __init__(self):
        self.documents: Dict[str, str] = {}

    def analyze_diagnostics(self, uri: str, text: str) -> List[Dict[str, Any]]:
        diagnostics = []
        try:
            # Step 1: Preprocessor
            processed = Preprocessor().process(text)
            # Step 2: Lexer
            tokens = Lexer(processed).tokenize()
            # Step 3: Parser
            ast = Parser(tokens).parse()
            # Step 4: Semantic Analysis
            analyzer = SemanticAnalyzer()
            analyzer.analyze(ast)
        except PreprocessorError as pe:
            line = getattr(pe, "line", 1) - 1
            diagnostics.append({
                "range": {
                    "start": {"line": max(0, line), "character": 0},
                    "end": {"line": max(0, line), "character": 80}
                },
                "severity": 1,  # Error
                "message": f"Preprocessor error: {pe}",
                "source": "gpx"
            })
        except LexerError as le:
            line = getattr(le, "line", 1) - 1
            col = getattr(le, "column", 1) - 1
            diagnostics.append({
                "range": {
                    "start": {"line": max(0, line), "character": max(0, col)},
                    "end": {"line": max(0, line), "character": max(0, col + 1)}
                },
                "severity": 1,
                "message": f"Lexer error: {le}",
                "source": "gpx"
            })
        except ParserError as pe:
            tok = getattr(pe, "token", None)
            line = (tok.line - 1) if tok else 0
            col = (tok.column - 1) if tok else 0
            diagnostics.append({
                "range": {
                    "start": {"line": max(0, line), "character": max(0, col)},
                    "end": {"line": max(0, line), "character": max(0, col + 1)}
                },
                "severity": 1,
                "message": f"Syntax error: {pe}",
                "source": "gpx"
            })
        except SemanticError as se:
            diagnostics.append({
                "range": {
                    "start": {"line": 0, "character": 0},
                    "end": {"line": 0, "character": 40}
                },
                "severity": 1,
                "message": f"Semantic error: {se}",
                "source": "gpx"
            })
        except Exception as e:
            diagnostics.append({
                "range": {
                    "start": {"line": 0, "character": 0},
                    "end": {"line": 0, "character": 20}
                },
                "severity": 2,  # Warning
                "message": str(e),
                "source": "gpx"
            })
        return diagnostics

    def handle_request(self, req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = req.get("method")
        msg_id = req.get("id")
        params = req.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "capabilities": {
                        "textDocumentSync": 1,  # Full sync
                        "completionProvider": {
                            "resolveProvider": False,
                            "triggerCharacters": [".", ":", "<", "#"]
                        },
                        "hoverProvider": True
                    },
                    "serverInfo": {
                        "name": "gpx-lsp",
                        "version": "0.9.0"
                    }
                }
            }

        elif method == "textDocument/completion":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "isIncomplete": False,
                    "items": COMPLETION_ITEMS
                }
            }

        elif method == "textDocument/hover":
            position = params.get("position", {})
            uri = params.get("textDocument", {}).get("uri", "")
            doc = self.documents.get(uri, "")
            lines = doc.splitlines()
            line_idx = position.get("line", 0)
            char_idx = position.get("character", 0)

            hover_content = None
            if 0 <= line_idx < len(lines):
                line = lines[line_idx]
                for word, doc_text in HOVER_DOCS.items():
                    if word in line:
                        hover_content = doc_text
                        break

            if hover_content:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "contents": {"kind": "markdown", "value": hover_content}
                    }
                }
            return {"jsonrpc": "2.0", "id": msg_id, "result": None}

        elif method == "shutdown":
            return {"jsonrpc": "2.0", "id": msg_id, "result": None}

        return None

    def handle_notification(self, notif: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = notif.get("method")
        params = notif.get("params", {})

        if method in ("textDocument/didOpen", "textDocument/didChange"):
            doc_info = params.get("textDocument", {})
            uri = doc_info.get("uri", "")
            text = doc_info.get("text", "")
            if not text and "contentChanges" in params:
                changes = params.get("contentChanges", [])
                if changes:
                    text = changes[0].get("text", "")

            if uri and text:
                self.documents[uri] = text
                diags = self.analyze_diagnostics(uri, text)
                return {
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {
                        "uri": uri,
                        "diagnostics": diags
                    }
                }
        return None

    def run_stdio(self):
        """Standard JSON-RPC LSP event loop over stdio."""
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if line.startswith("Content-Length:"):
                    length = int(line.split(":")[1].strip())
                    # Consume empty line
                    sys.stdin.readline()
                    body = sys.stdin.read(length)
                    data = json.loads(body)

                    if "id" in data:
                        resp = self.handle_request(data)
                        if resp:
                            self._send(resp)
                    else:
                        resp_notif = self.handle_notification(data)
                        if resp_notif:
                            self._send(resp_notif)
            except Exception:
                break

    def _send(self, payload: Dict[str, Any]):
        body = json.dumps(payload)
        header = f"Content-Length: {len(body)}\r\n\r\n"
        sys.stdout.write(header + body)
        sys.stdout.flush()


if __name__ == "__main__":
    server = GPXLanguageServer()
    server.run_stdio()
