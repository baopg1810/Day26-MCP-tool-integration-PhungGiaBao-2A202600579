import os
import sqlite3

class ValidationError(Exception):
    """Raised when a database request cannot be safely executed due to validation failure."""
    pass

class SQLiteAdapter:
    def __init__(self, db_path=None):
        if db_path is None:
            db_dir = os.path.dirname(os.path.abspath(__file__))
            self.db_path = os.path.join(db_dir, "sqlite_lab.db")
        else:
            self.db_path = db_path
        
        self.allowed_operators = {"=", "!=", ">", "<", ">=", "<=", "LIKE", "IN"}
        self.allowed_metrics = {"count", "avg", "sum", "min", "max"}
        self.schema_cache = {}
        self.refresh_schema()

    def connect(self):
        """Returns a SQLite connection with Row factory enabled."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # Enable foreign keys support
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def refresh_schema(self):
        """Dynamically queries database system tables to cache schemas."""
        if not os.path.exists(self.db_path):
            # Database does not exist yet; schema cache remains empty
            return
        
        conn = self.connect()
        try:
            cursor = conn.cursor()
            # Get user tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            tables = [row["name"] for row in cursor.fetchall()]
            
            new_cache = {}
            for table in tables:
                cursor.execute(f"PRAGMA table_info({table});")  # Safe since table is fetched directly from sqlite_master
                cols = cursor.fetchall()
                columns = {}
                pk = None
                for col in cols:
                    col_name = col["name"]
                    columns[col_name] = col["type"]
                    if col["pk"] == 1:
                        pk = col_name
                new_cache[table] = {
                    "columns": columns,
                    "pk": pk
                }
            self.schema_cache = new_cache
        finally:
            conn.close()

    def list_tables(self):
        """Returns the list of user tables."""
        self.refresh_schema()
        return list(self.schema_cache.keys())

    def get_table_schema(self, table):
        """Returns schema details for a specific table."""
        self.refresh_schema()
        self.validate_table(table)
        return self.schema_cache[table]

    def validate_table(self, table):
        """Raises ValidationError if table does not exist."""
        if table not in self.schema_cache:
            raise ValidationError(f"Table '{table}' does not exist.")

    def validate_column(self, table, column):
        """Raises ValidationError if column does not exist on table."""
        self.validate_table(table)
        if column not in self.schema_cache[table]["columns"]:
            raise ValidationError(f"Column '{column}' does not exist in table '{table}'.")

    def _build_where_clause(self, table, filters):
        """
        Parses filters dictionary and returns (where_sql, params).
        Supported formats:
        - {"col": val} -> col = val
        - {"col": {">": val}} -> col > val
        - {"col": {"IN": [val1, val2]}} -> col IN (?, ?)
        """
        if not filters:
            return "", []

        where_parts = []
        params = []

        for col, cond in filters.items():
            self.validate_column(table, col)

            if isinstance(cond, dict):
                for op, val in cond.items():
                    op_upper = op.upper()
                    if op_upper not in self.allowed_operators:
                        raise ValidationError(f"Unsupported operator: {op_upper}")

                    if op_upper == "IN":
                        if not isinstance(val, (list, tuple)):
                            raise ValidationError("Value for 'IN' operator must be a list or tuple.")
                        if not val:
                            raise ValidationError("List for 'IN' operator cannot be empty.")
                        placeholders = ", ".join(["?"] * len(val))
                        where_parts.append(f"{col} IN ({placeholders})")
                        params.extend(val)
                    else:
                        where_parts.append(f"{col} {op_upper} ?")
                        params.append(val)
            else:
                where_parts.append(f"{col} = ?")
                params.append(cond)

        return " WHERE " + " AND ".join(where_parts), params

    def search(self, table, columns=None, filters=None, limit=20, offset=0, order_by=None, descending=False):
        """
        Executes a safe SELECT query on the table.
        """
        self.refresh_schema()
        self.validate_table(table)

        # Validate columns
        if columns:
            for col in columns:
                self.validate_column(table, col)
            cols_str = ", ".join(columns)
        else:
            cols_str = "*"

        # Build WHERE
        where_sql, params = self._build_where_clause(table, filters)

        # Build ORDER BY
        order_sql = ""
        if order_by:
            self.validate_column(table, order_by)
            direction = "DESC" if descending else "ASC"
            order_sql = f" ORDER BY {order_by} {direction}"

        # Pagination validation
        if not isinstance(limit, int) or limit < 0:
            raise ValidationError("Limit must be a non-negative integer.")
        if not isinstance(offset, int) or offset < 0:
            raise ValidationError("Offset must be a non-negative integer.")

        sql = f"SELECT {cols_str} FROM {table}{where_sql}{order_sql} LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        conn = self.connect()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def insert(self, table, values):
        """
        Inserts a row and returns the inserted payload.
        """
        self.refresh_schema()
        self.validate_table(table)

        if not values or not isinstance(values, dict):
            raise ValidationError("Values must be a non-empty dictionary.")

        cols = []
        placeholders = []
        params = []

        for col, val in values.items():
            self.validate_column(table, col)
            cols.append(col)
            placeholders.append("?")
            params.append(val)

        cols_str = ", ".join(cols)
        placeholders_str = ", ".join(placeholders)

        sql = f"INSERT INTO {table} ({cols_str}) VALUES ({placeholders_str})"

        conn = self.connect()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()

            # Retrieve the inserted row
            last_id = cursor.lastrowid
            pk_col = self.schema_cache[table]["pk"]

            if pk_col:
                pk_val = values.get(pk_col) or last_id
                if pk_val is not None:
                    cursor.execute(f"SELECT * FROM {table} WHERE {pk_col} = ?", (pk_val,))
                    inserted = cursor.fetchone()
                    if inserted:
                        return dict(inserted)
            
            return values
        except sqlite3.IntegrityError as e:
            raise ValidationError(f"Database integrity error: {e}")
        finally:
            conn.close()

    def aggregate(self, table, metric, column=None, filters=None, group_by=None):
        """
        Calculates aggregates (count, avg, sum, min, max) over a table.
        """
        self.refresh_schema()
        self.validate_table(table)

        metric_lower = metric.lower()
        if metric_lower not in self.allowed_metrics:
            raise ValidationError(f"Unsupported aggregate metric: {metric_lower}")

        metric_func = metric_lower.upper()

        if metric_lower != "count" and not column:
            raise ValidationError(f"Column is required for '{metric_lower}' metric.")

        if column:
            self.validate_column(table, column)
            column_str = column
        else:
            column_str = "*"

        # Build select list
        select_parts = []
        group_by_cols = []
        if group_by:
            if isinstance(group_by, str):
                group_by_cols = [group_by]
            elif isinstance(group_by, list):
                group_by_cols = group_by
            else:
                raise ValidationError("Group_by must be a string or list of strings.")

            for col in group_by_cols:
                self.validate_column(table, col)
                select_parts.append(col)

        select_parts.append(f"{metric_func}({column_str}) AS value")
        select_clause = ", ".join(select_parts)

        # Build WHERE
        where_sql, params = self._build_where_clause(table, filters)

        # Build GROUP BY
        group_by_sql = ""
        if group_by_cols:
            group_by_sql = f" GROUP BY {', '.join(group_by_cols)}"

        sql = f"SELECT {select_clause} FROM {table}{where_sql}{group_by_sql}"

        conn = self.connect()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
