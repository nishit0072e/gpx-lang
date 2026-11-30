"""
Unit tests for the GPX Debug Adapter Protocol (DAP) Server.
"""

import unittest
from compiler.dap import GPXDebugAdapterServer


class TestGPXDebugAdapter(unittest.TestCase):
    def setUp(self):
        self.dap = GPXDebugAdapterServer()

    def test_dap_initialize_capabilities(self):
        req = {"seq": 1, "command": "initialize", "arguments": {}}
        self.dap.dispatch_request(req)
        self.assertTrue(self.dap.running)

    def test_dap_launch_and_step_cycle(self):
        # 1. Initialize
        self.dap.dispatch_request({"seq": 1, "command": "initialize", "arguments": {}})
        # 2. Launch valid file
        self.dap.dispatch_request({
            "seq": 2,
            "command": "launch",
            "arguments": {
                "program": "examples/01_arithmetic.gpx",
                "stopOnEntry": True
            }
        })
        self.assertIsNotNone(self.dap.debugger)

        # 3. Configuration Done
        self.dap.dispatch_request({"seq": 3, "command": "configurationDone", "arguments": {}})

        # 4. Threads
        self.dap.dispatch_request({"seq": 4, "command": "threads", "arguments": {}})

        # 5. Stack Trace
        self.dap.dispatch_request({"seq": 5, "command": "stackTrace", "arguments": {}})

        # 6. Scopes
        self.dap.dispatch_request({"seq": 6, "command": "scopes", "arguments": {"frameId": 1}})

        # 7. Variables
        self.dap.dispatch_request({"seq": 7, "command": "variables", "arguments": {"variablesReference": 1001}})

        # 8. Step Over
        self.dap.dispatch_request({"seq": 8, "command": "next", "arguments": {}})

        # 9. Step Back (Time-travel)
        self.dap.dispatch_request({"seq": 9, "command": "stepBack", "arguments": {}})

        # 10. Continue
        self.dap.dispatch_request({"seq": 10, "command": "continue", "arguments": {}})

    def test_dap_launch_missing_file_error(self):
        self.dap.dispatch_request({
            "seq": 1,
            "command": "launch",
            "arguments": {"program": "nonexistent_file_123.gpx"}
        })
        self.assertIsNone(self.dap.debugger)


if __name__ == "__main__":
    unittest.main()
