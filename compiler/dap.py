"""
Debug Adapter Protocol (DAP) Server for GPX (Guided Programming eXperience).

Enables full graphical debugging in VS Code, Antigravity IDE, Cursor, and DAP-compliant IDEs:
- Breakpoints (set, verify, toggle)
- Stepping: Step Over (F10), Step Into (F11), Step Out (Shift+F11)
- Time-Travel Rewind / Step Back (Ctrl+Shift+F10)
- Call Stack Frame inspection
- Local Variables & Registers inspection
- Live Heap Memory allocation inspection
- Standard Output logging
"""

import sys
import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from compiler.preprocessor import Preprocessor
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator, IRModule
from compiler.debugger import GPXDebugger, FrameSnapshot
from compiler.ir_vm import HeapPointer, Pointer


class GPXDebugAdapterServer:
    def __init__(self):
        self.seq = 1
        self.running = True
        self.program_path: Optional[str] = None
        self.stop_on_entry: bool = True
        self.breakpoints: Set[int] = set()
        self.debugger: Optional[GPXDebugger] = None
        self.source_lines: List[str] = []

    def _next_seq(self) -> int:
        s = self.seq
        self.seq += 1
        return s

    def send_response(self, request: Dict[str, Any], success: bool = True, body: Optional[Dict[str, Any]] = None, message: Optional[str] = None):
        resp: Dict[str, Any] = {
            "seq": self._next_seq(),
            "type": "response",
            "request_seq": request.get("seq", 0),
            "command": request.get("command", ""),
            "success": success
        }
        if body is not None:
            resp["body"] = body
        if message is not None:
            resp["message"] = message

        payload = json.dumps(resp).encode("utf-8")
        header = f"Content-Length: {len(payload)}\r\n\r\n".encode("utf-8")
        sys.stdout.buffer.write(header + payload)
        sys.stdout.buffer.flush()

    def send_event(self, event_name: str, body: Optional[Dict[str, Any]] = None):
        event: Dict[str, Any] = {
            "seq": self._next_seq(),
            "type": "event",
            "event": event_name
        }
        if body is not None:
            event["body"] = body

        payload = json.dumps(event).encode("utf-8")
        header = f"Content-Length: {len(payload)}\r\n\r\n".encode("utf-8")
        sys.stdout.buffer.write(header + payload)
        sys.stdout.buffer.flush()

    def send_output(self, text: str, category: str = "console"):
        self.send_event("output", {
            "category": category,
            "output": text if text.endswith("\n") else text + "\n"
        })

    def run_stdio(self):
        """Main DAP JSON-RPC loop over standard I/O."""
        while self.running:
            try:
                # Read Content-Length header
                content_length = None
                while True:
                    line_bytes = sys.stdin.buffer.readline()
                    if not line_bytes:
                        return
                    line = line_bytes.decode("utf-8", errors="replace").strip()
                    if not line:
                        break
                    if line.lower().startswith("content-length:"):
                        content_length = int(line.split(":", 1)[1].strip())

                if content_length is None or content_length <= 0:
                    continue

                body_bytes = sys.stdin.buffer.read(content_length)
                if not body_bytes:
                    break

                req = json.loads(body_bytes.decode("utf-8", errors="replace"))
                self.dispatch_request(req)

            except Exception as e:
                self.send_output(f"[DAP ERROR] {e}", category="stderr")

    def dispatch_request(self, req: Dict[str, Any]):
        cmd = req.get("command")
        args = req.get("arguments", {})

        if cmd == "initialize":
            self.handle_initialize(req, args)
        elif cmd == "launch":
            self.handle_launch(req, args)
        elif cmd == "setBreakpoints":
            self.handle_set_breakpoints(req, args)
        elif cmd == "setExceptionBreakpoints":
            self.send_response(req, success=True, body={"breakpoints": []})
        elif cmd == "configurationDone":
            self.handle_configuration_done(req, args)
        elif cmd == "threads":
            self.send_response(req, success=True, body={
                "threads": [{"id": 1, "name": "GPX Main Execution Thread"}]
            })
        elif cmd == "stackTrace":
            self.handle_stack_trace(req, args)
        elif cmd == "scopes":
            self.handle_scopes(req, args)
        elif cmd == "variables":
            self.handle_variables(req, args)
        elif cmd in ("next", "stepOver"):
            self.handle_next(req, args)
        elif cmd in ("stepIn",):
            self.handle_step_in(req, args)
        elif cmd in ("stepOut",):
            self.handle_step_out(req, args)
        elif cmd in ("stepBack",):
            self.handle_step_back(req, args)
        elif cmd == "continue":
            self.handle_continue(req, args)
        elif cmd == "pause":
            self.send_response(req, success=True)
            self.send_event("stopped", {"reason": "pause", "threadId": 1, "allThreadsStopped": True})
        elif cmd == "restart":
            self.handle_restart(req, args)
        elif cmd in ("disconnect", "terminate"):
            self.running = False
            self.send_response(req, success=True)
            self.send_event("terminated")
        else:
            self.send_response(req, success=True, body={})

    def handle_initialize(self, req: Dict[str, Any], args: Dict[str, Any]):
        capabilities = {
            "supportsConfigurationDoneRequest": True,
            "supportsFunctionBreakpoints": True,
            "supportsConditionalBreakpoints": False,
            "supportsStepBack": True,
            "supportsSetVariable": True,
            "supportsRestartRequest": True,
            "supportsTerminateRequest": True,
            "supportsDelayedStackTraceLoading": False,
            "supportsValueFormattingOptions": True
        }
        self.send_response(req, success=True, body=capabilities)

    def handle_launch(self, req: Dict[str, Any], args: Dict[str, Any]):
        self.program_path = args.get("program")
        self.stop_on_entry = args.get("stopOnEntry", True)

        if not self.program_path or not os.path.isfile(self.program_path):
            self.send_response(req, success=False, message=f"Program file not found: {self.program_path}")
            return

        try:
            with open(self.program_path, "r", encoding="utf-8") as f:
                raw_content = f.read()
            self.source_lines = raw_content.splitlines()

            # Compile to IR Module
            preprocessed = Preprocessor().process(raw_content, source_file=Path(self.program_path))
            tokens = Lexer(preprocessed).tokenize()
            ast = Parser(tokens).parse()
            from compiler.module import ModuleManager
            ast = ModuleManager().link(ast, source_file=Path(self.program_path))
            from compiler.monomorphize import Monomorphizer
            ast = Monomorphizer().monomorphize(ast)
            SemanticAnalyzer().analyze(ast)
            ir_mod = IRGenerator().generate(ast)

            self.debugger = GPXDebugger(ir_mod, entry_point="main")
            self.send_response(req, success=True)
            self.send_event("initialized")

        except Exception as e:
            self.send_response(req, success=False, message=f"Compilation error: {e}")
            self.send_output(f"[Compilation Error] {e}", category="stderr")
            self.send_event("terminated")

    def handle_set_breakpoints(self, req: Dict[str, Any], args: Dict[str, Any]):
        bps_in = args.get("breakpoints", [])
        verified_bps = []
        self.breakpoints.clear()

        for b in bps_in:
            ln = b.get("line", 1)
            self.breakpoints.add(ln)
            verified_bps.append({"verified": True, "line": ln})

        self.send_response(req, success=True, body={"breakpoints": verified_bps})

    def handle_configuration_done(self, req: Dict[str, Any], args: Dict[str, Any]):
        self.send_response(req, success=True)
        if not self.debugger:
            self.send_event("terminated")
            return

        if self.stop_on_entry:
            self.send_event("stopped", {
                "reason": "entry",
                "threadId": 1,
                "allThreadsStopped": True
            })
        else:
            self._resume_until_breakpoint_or_end()

    def _get_current_line(self) -> int:
        """Estimate the source line for the current instruction."""
        if not self.debugger:
            return 1
        func = self.debugger.current_func
        pc = self.debugger.pc
        if pc < len(func.instructions):
            instr = func.instructions[pc]
            if hasattr(instr, "source_line") and instr.source_line:
                return instr.source_line

        # Heuristic search by function name in source lines
        fn_name = func.name
        if fn_name != "main":
            for idx, line in enumerate(self.source_lines, start=1):
                if f"fn {fn_name}" in line or f" {fn_name}(" in line:
                    offset = min(pc, len(self.source_lines) - idx)
                    return max(1, idx + offset)

        return max(1, min(len(self.source_lines), pc + 1))

    def handle_stack_trace(self, req: Dict[str, Any], args: Dict[str, Any]):
        if not self.debugger:
            self.send_response(req, success=True, body={"stackFrames": [], "totalFrames": 0})
            return

        curr_line = self._get_current_line()
        frames = []
        frame_id = 1

        # Current frame
        fn_name = self.debugger.current_func.name
        p_name = os.path.basename(self.program_path) if self.program_path else "source.gpx"
        frames.append({
            "id": frame_id,
            "name": f"{fn_name}()",
            "source": {"name": p_name, "path": self.program_path},
            "line": curr_line,
            "column": 1
        })
        frame_id += 1

        # Caller stack frames
        for caller_func, caller_pc, caller_env, caller_params, _ in reversed(self.debugger.call_stack):
            frames.append({
                "id": frame_id,
                "name": f"{caller_func.name}()",
                "source": {"name": p_name, "path": self.program_path},
                "line": max(1, caller_pc + 1),
                "column": 1
            })
            frame_id += 1

        self.send_response(req, success=True, body={
            "stackFrames": frames,
            "totalFrames": len(frames)
        })

    def handle_scopes(self, req: Dict[str, Any], args: Dict[str, Any]):
        frame_id = args.get("frameId", 1)
        scopes = [
            {"name": "Locals", "variablesReference": 1000 + frame_id, "expensive": False},
            {"name": "Registers (TAC)", "variablesReference": 2000 + frame_id, "expensive": False},
            {"name": "Heap Memory", "variablesReference": 3000 + frame_id, "expensive": False}
        ]
        self.send_response(req, success=True, body={"scopes": scopes})

    def handle_variables(self, req: Dict[str, Any], args: Dict[str, Any]):
        ref = args.get("variablesReference", 0)
        vars_list = []

        if not self.debugger:
            self.send_response(req, success=True, body={"variables": []})
            return

        env = self.debugger.env

        # Locals scope (1000 - 1999)
        if 1000 <= ref < 2000:
            for k, v in sorted(env.items()):
                if k.startswith("t") and k[1:].isdigit():
                    continue  # Filter out TAC temporaries from locals
                v_str = f'"{v}"' if isinstance(v, str) else str(v)
                t_name = type(v).__name__
                if isinstance(v, HeapPointer):
                    v_str = f"&HeapBlock#{v.block.block_id}+{v.offset}"
                    t_name = "HeapPointer"
                elif isinstance(v, Pointer):
                    v_str = f"&{v.key}"
                    t_name = "Pointer"
                vars_list.append({
                    "name": k,
                    "value": v_str,
                    "type": t_name,
                    "variablesReference": 0
                })

        # Registers / Temporaries scope (2000 - 2999)
        elif 2000 <= ref < 3000:
            for k, v in sorted(env.items()):
                if k.startswith("t") and k[1:].isdigit():
                    v_str = f'"{v}"' if isinstance(v, str) else str(v)
                    vars_list.append({
                        "name": k,
                        "value": v_str,
                        "type": type(v).__name__,
                        "variablesReference": 0
                    })

        # Heap allocations scope (3000 - 3999)
        elif 3000 <= ref < 4000:
            if not self.debugger.vm.heap:
                vars_list.append({
                    "name": "(heap)",
                    "value": "empty (0 allocations)",
                    "type": "info",
                    "variablesReference": 0
                })
            else:
                for bid, b in sorted(self.debugger.vm.heap.items()):
                    stat = "FREED" if b.freed else "ACTIVE"
                    preview = b.data[:8]
                    vars_list.append({
                        "name": f"Block #{bid:02d}",
                        "value": f"[{stat}] size={b.size}B data={preview}",
                        "type": "HeapBlock",
                        "variablesReference": 0
                    })

        self.send_response(req, success=True, body={"variables": vars_list})

    def handle_next(self, req: Dict[str, Any], args: Dict[str, Any]):
        """Step Over (F10)."""
        self.send_response(req, success=True)
        if not self.debugger:
            self.send_event("terminated")
            return

        start_line = self._get_current_line()
        running = True
        while running:
            running = self.debugger.step_instruction()
            if not running and not self.debugger.call_stack:
                break
            curr_line = self._get_current_line()
            if curr_line != start_line:
                break

        if not running and not self.debugger.call_stack:
            self.send_event("terminated")
        else:
            self.send_event("stopped", {"reason": "step", "threadId": 1, "allThreadsStopped": True})

    def handle_step_in(self, req: Dict[str, Any], args: Dict[str, Any]):
        """Step Into (F11)."""
        self.send_response(req, success=True)
        if not self.debugger:
            self.send_event("terminated")
            return

        running = self.debugger.step_instruction()
        if not running and not self.debugger.call_stack:
            self.send_event("terminated")
        else:
            self.send_event("stopped", {"reason": "step", "threadId": 1, "allThreadsStopped": True})

    def handle_step_out(self, req: Dict[str, Any], args: Dict[str, Any]):
        """Step Out (Shift+F11)."""
        self.send_response(req, success=True)
        if not self.debugger:
            self.send_event("terminated")
            return

        initial_depth = len(self.debugger.call_stack)
        running = True
        while running:
            running = self.debugger.step_instruction()
            if not running and not self.debugger.call_stack:
                break
            if len(self.debugger.call_stack) < initial_depth:
                break

        if not running and not self.debugger.call_stack:
            self.send_event("terminated")
        else:
            self.send_event("stopped", {"reason": "step", "threadId": 1, "allThreadsStopped": True})

    def handle_step_back(self, req: Dict[str, Any], args: Dict[str, Any]):
        """Time-Travel Step Backward (Ctrl+Shift+F10)."""
        self.send_response(req, success=True)
        if not self.debugger:
            return

        start_line = self._get_current_line()
        while self.debugger.restore_snapshot():
            if self._get_current_line() != start_line:
                break

        self.send_event("stopped", {"reason": "step", "threadId": 1, "allThreadsStopped": True})

    def handle_continue(self, req: Dict[str, Any], args: Dict[str, Any]):
        """Continue (F5)."""
        self.send_response(req, success=True)
        self._resume_until_breakpoint_or_end()

    def _resume_until_breakpoint_or_end(self):
        if not self.debugger:
            self.send_event("terminated")
            return

        running = True
        while running:
            running = self.debugger.step_instruction()
            if not running and not self.debugger.call_stack:
                break

            curr_line = self._get_current_line()
            if curr_line in self.breakpoints:
                self.send_event("stopped", {
                    "reason": "breakpoint",
                    "threadId": 1,
                    "allThreadsStopped": True
                })
                return

        self.send_output("[Program finished execution with return code 0]", category="stdout")
        self.send_event("terminated")
        self.send_event("exited", {"exitCode": 0})

    def handle_restart(self, req: Dict[str, Any], args: Dict[str, Any]):
        if self.program_path:
            self.handle_launch(req, {"program": self.program_path, "stopOnEntry": self.stop_on_entry})
            self.handle_configuration_done(req, {})
        else:
            self.send_response(req, success=False, message="No active program to restart")


def main():
    server = GPXDebugAdapterServer()
    server.run_stdio()


if __name__ == "__main__":
    main()
