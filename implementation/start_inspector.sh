#!/bin/bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "Starting MCP Inspector..."
if [ -f "../.venv/Scripts/python.exe" ]; then
    npx -y @modelcontextprotocol/inspector ../.venv/Scripts/python.exe mcp_server.py
else
    npx -y @modelcontextprotocol/inspector ../.venv/bin/python mcp_server.py
fi
