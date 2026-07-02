# SQLite Database MCP Server (FastMCP)

This repository contains a Model Context Protocol (MCP) server built with Python and `FastMCP`. The server exposes a SQLite database containing a student enrollment system.

## Project Structure

```text
implementation/
  db.py                # Database adapter (validation, parameters, query execution)
  init_db.py           # Database schema definition and seed data
  mcp_server.py        # FastMCP Server definition (tools, resources)
  verify_server.py     # Programmatic smoke test verification script
  start_inspector.bat  # Helper batch file for Windows to launch MCP Inspector
  start_inspector.sh   # Helper shell script to launch MCP Inspector
  tests/
    test_server.py     # Comprehensive unit tests suite (17 tests)
```

## Relational Schema

The seeded SQLite database contains three tables representing a student enrollment system:

1. **`students`**:
   - `id` (INTEGER, Primary Key, Autoincrement)
   - `name` (TEXT, Not Null)
   - `cohort` (TEXT, Not Null)
   - `email` (TEXT, Unique, Not Null)

2. **`courses`**:
   - `id` (INTEGER, Primary Key, Autoincrement)
   - `title` (TEXT, Not Null)
   - `code` (TEXT, Unique, Not Null)
   - `credits` (INTEGER, Not Null)

3. **`enrollments`**:
   - `id` (INTEGER, Primary Key, Autoincrement)
   - `student_id` (INTEGER, Foreign Key referencing `students.id`)
   - `course_id` (INTEGER, Foreign Key referencing `courses.id`)
   - `score` (REAL, Not Null)

---

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js (for running MCP Inspector via `npx`)

### 2. Setup Virtual Environment & Install Dependencies
Run the following commands in the project root directory:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install FastMCP and required packages
pip install fastmcp
```

### 3. Initialize & Seed SQLite Database
Generate the database file and populate it with seed data:

```bash
python implementation/init_db.py
```
*This creates the database at `implementation/sqlite_lab.db`.*

---

## Testing & Verification

### 1. Run Automated Unit Tests
To verify all operations (searches, insertions, aggregations, safety validations), run the unit test suite:

```bash
python -m unittest discover -s implementation/tests -p "test_*.py"
```

### 2. Run Programmatic Smoke Tests
Verify safe query execution and error catching with the verify script:

```bash
python implementation/verify_server.py
```

### 3. Launch MCP Inspector
To manually test tool calls and inspect schemas inside a web UI:

- **On Windows**: Double-click `implementation/start_inspector.bat` or run:
  ```cmd
  implementation\start_inspector.bat
  ```
- **On macOS/Linux**: Run:
  ```bash
  bash implementation/start_inspector.sh
  ```

---

## MCP Server Specifications

### 1. Tools

#### `search`
Search records in a table using safe query structures.
- **Arguments**:
  - `table` (str): Table name.
  - `filters` (dict, optional): Conditions. (e.g. `{"cohort": "A1"}`, `{"score": {">": 80}}`, or `{"cohort": {"IN": ["A1", "B2"]}}`).
  - `columns` (list, optional): Select columns to return.
  - `limit` (int, optional): Max results (default: 20).
  - `offset` (int, optional): Skip results (default: 0).
  - `order_by` (str, optional): Sorting column.
  - `descending` (bool, optional): Decending order flag.

#### `insert`
Insert a new record. Returns the newly inserted record.
- **Arguments**:
  - `table` (str): Table name.
  - `values` (dict): Column-value pairs.

#### `aggregate`
Calculate aggregate values on numeric fields.
- **Arguments**:
  - `table` (str): Table name.
  - `metric` (str): Metric (`count`, `avg`, `sum`, `min`, `max`).
  - `column` (str, optional): Column name (required for metrics other than count).
  - `filters` (dict, optional): Filters to apply before aggregate.
  - `group_by` (list, optional): Column names to group results by.

---

### 2. Resources

#### Full Database Schema
- **URI**: `schema://database`
- **Returns**: A JSON representation of all tables, columns, column types, and primary key definitions.

#### Single Table Schema
- **URI Template**: `schema://table/{table_name}`
- **Returns**: A JSON description of the specified table schema.

---

## Safety and SQL Injection Prevention
This server has robust protection against SQL injections:
- Table and column names are validated against the database schema before SQL compilation. Any unrecognized table/column is immediately rejected.
- All filter values and insertion values are bound dynamically using `?` placeholders.
- Sorting directions, LIMIT/OFFSET pagination arguments, and aggregate metrics are checked against whitelists.

---

## Client Integration Guidelines

### 1. Claude Code
Create a `.mcp.json` file in your project or home directory:

```json
{
  "mcpServers": {
    "sqlite-lab": {
      "type": "stdio",
      "command": "python",
      "args": ["C:/ABSOLUTE/PATH/TO/implementation/mcp_server.py"],
      "env": {}
    }
  }
}
```
*(Replace `C:/ABSOLUTE/PATH/TO` with the actual path to the repository directory)*

### 2. Gemini CLI
To configure the server with the Gemini CLI, run:

```bash
gemini mcp add sqlite-lab C:/ABSOLUTE/PATH/TO/python C:/ABSOLUTE/PATH/TO/implementation/mcp_server.py --description "SQLite lab FastMCP server" --timeout 10000
```
Then run a prompt query with the MCP server:
```bash
gemini --allowed-mcp-server-names sqlite-lab --yolo -p "Use the sqlite-lab server to show the average score by cohort"
```