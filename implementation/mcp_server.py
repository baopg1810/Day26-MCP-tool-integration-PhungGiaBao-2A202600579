import os
import json
from fastmcp import FastMCP
from db import SQLiteAdapter, ValidationError

# Initialize FastMCP Server
mcp = FastMCP("SQLite Lab MCP Server")

# Instantiate DB adapter pointing to sqlite_lab.db
DB_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(DB_DIR, "sqlite_lab.db")
adapter = SQLiteAdapter(db_path)

@mcp.tool(name="search")
def search(
    table: str, 
    filters: dict = None, 
    columns: list = None, 
    limit: int = 20, 
    offset: int = 0, 
    order_by: str = None, 
    descending: bool = False
) -> str:
    """
    Search records from a table with optional filters, column selection, ordering, and pagination.
    
    Args:
        table: Name of the table to search (e.g., 'students', 'courses', 'enrollments').
        filters: Optional dictionary of filter conditions. Supported formats:
                 - {"col": val} for equality
                 - {"col": {">": val}} or {"col": {"LIKE": "%val%"}} for operator filters
                 - {"col": {"IN": [val1, val2]}} for list filters
        columns: Optional list of specific columns to retrieve. Defaults to all columns.
        limit: Max number of rows to return (default 20). Must be non-negative.
        offset: Number of rows to skip (default 0). Must be non-negative.
        order_by: Optional column to sort by.
        descending: Set to True for descending sort, False for ascending.
    """
    try:
        results = adapter.search(
            table=table,
            columns=columns,
            filters=filters,
            limit=limit,
            offset=offset,
            order_by=order_by,
            descending=descending
        )
        return json.dumps(results, indent=2)
    except ValidationError as e:
        return f"Validation Error: {e}"
    except Exception as e:
        return f"Error executing search: {e}"

@mcp.tool(name="insert")
def insert(table: str, values: dict) -> str:
    """
    Insert a new row into the specified table.
    
    Args:
        table: Name of the table to insert into (e.g., 'students', 'courses', 'enrollments').
        values: Dictionary mapping column names to their respective values to insert.
    """
    try:
        result = adapter.insert(table, values)
        return json.dumps(result, indent=2)
    except ValidationError as e:
        return f"Validation Error: {e}"
    except Exception as e:
        return f"Error executing insert: {e}"

@mcp.tool(name="aggregate")
def aggregate(
    table: str, 
    metric: str, 
    column: str = None, 
    filters: dict = None, 
    group_by: list = None
) -> str:
    """
    Calculate aggregate metrics (COUNT, AVG, SUM, MIN, MAX) over a table.
    
    Args:
        table: Name of the table to query.
        metric: Aggregate metric to compute. Supported: 'count', 'avg', 'sum', 'min', 'max'.
        column: The column to aggregate (required for all metrics except count).
        filters: Optional filters dictionary to restrict rows before aggregating.
        group_by: Optional column name or list of columns to group results by.
    """
    try:
        results = adapter.aggregate(
            table=table,
            metric=metric,
            column=column,
            filters=filters,
            group_by=group_by
        )
        return json.dumps(results, indent=2)
    except ValidationError as e:
        return f"Validation Error: {e}"
    except Exception as e:
        return f"Error executing aggregate: {e}"

@mcp.resource("schema://database")
def database_schema() -> str:
    """Exposes the full schema of the SQLite database."""
    try:
        adapter.refresh_schema()
        return json.dumps(adapter.schema_cache, indent=2)
    except Exception as e:
        return f"Error reading schema: {e}"

@mcp.resource("schema://table/{table_name}")
def table_schema(table_name: str) -> str:
    """
    Exposes the schema of a specific table.
    
    Args:
        table_name: The name of the table to fetch the schema for.
    """
    try:
        schema = adapter.get_table_schema(table_name)
        return json.dumps(schema, indent=2)
    except ValidationError as e:
        return f"Validation Error: {e}"
    except Exception as e:
        return f"Error reading table schema: {e}"

if __name__ == "__main__":
    mcp.run()
