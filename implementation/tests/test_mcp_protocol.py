import os
import sys
import json
import subprocess
import unittest

class TestMCPProtocol(unittest.TestCase):
    def setUp(self):
        # Determine paths
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.python_exe = sys.executable
        self.server_script = os.path.join(self.base_dir, "implementation", "mcp_server.py")
        
        # Start server process in stdio mode
        self.process = subprocess.Popen(
            [self.python_exe, self.server_script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=0
        )

    def tearDown(self):
        # Close standard streams to prevent resource leaks
        self.process.stdin.close()
        self.process.stdout.close()
        self.process.stderr.close()
        # Terminate server process
        self.process.terminate()
        self.process.wait()

    def send_request(self, method, params, request_id):
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params
        }
        # Send json message followed by newline
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        
        # Read response line
        response_line = self.process.stdout.readline()
        if not response_line:
            # Check stderr for any crash logs
            err = self.process.stderr.read()
            raise RuntimeError(f"Server exited prematurely or did not respond. Stderr: {err}")
        return json.loads(response_line)

    def test_mcp_lifecycle_and_discovery(self):
        # 1. Send initialize request
        init_params = {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "mcp-test-suite", "version": "1.0"}
        }
        init_resp = self.send_request("initialize", init_params, 1)
        self.assertEqual(init_resp.get("jsonrpc"), "2.0")
        self.assertEqual(init_resp.get("id"), 1)
        self.assertIn("result", init_resp)
        self.assertIn("capabilities", init_resp["result"])
        
        # Send initialized notification
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        self.process.stdin.write(json.dumps(initialized_notification) + "\n")
        self.process.stdin.flush()

        # 2. Query tools/list to verify discovery
        tools_resp = self.send_request("tools/list", {}, 2)
        self.assertEqual(tools_resp.get("id"), 2)
        self.assertIn("result", tools_resp)
        tools = tools_resp["result"].get("tools", [])
        tool_names = [t["name"] for t in tools]
        
        self.assertIn("search", tool_names)
        self.assertIn("insert", tool_names)
        self.assertIn("aggregate", tool_names)
        
        # 3. Query resources/list to verify schema resource discovery
        res_resp = self.send_request("resources/list", {}, 3)
        self.assertEqual(res_resp.get("id"), 3)
        self.assertIn("result", res_resp)
        resources = res_resp["result"].get("resources", [])
        resource_uris = [r["uri"] for r in resources]
        
        self.assertIn("schema://database", resource_uris)

if __name__ == "__main__":
    unittest.main()
