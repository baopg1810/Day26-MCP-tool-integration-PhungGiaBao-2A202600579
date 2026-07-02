@echo off
REM Get directory of this batch file
set "DIR=%~dp0"
cd /d "%DIR%"

echo Starting MCP Inspector...
npx -y @modelcontextprotocol/inspector ..\.venv\Scripts\python.exe mcp_server.py
