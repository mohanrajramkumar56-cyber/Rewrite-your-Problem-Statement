"""
Code Generator - Generates ETL transformation code
Supports: Python (Polars), SQL, PySpark
"""

from typing import Dict, Any, List


class CodeGeneratorService:
    """Generate executable ETL code based on user's chosen language"""
    
    async def generate_code(self, plan: Dict, schema: Dict, language: str = "python") -> str:
        """Generate transformation code in specified language"""
        if language == "python":
            return self._gen_polars(plan, schema)
        elif language == "sql":
            return self._gen_sql(plan, schema)
        elif language == "pyspark":
            return self._gen_pyspark(plan, schema)
        return self._gen_polars(plan, schema)
    
    def _get_col_info(self, schema: Dict) -> tuple:
        """Extract column names and types from schema"""
        col_names = []
        col_types = {}
        for col in schema.get("columns", []):
            if isinstance(col, dict):
                name = col.get("name", "")
                col_names.append(name)
                col_types[name] = col.get("data_type", "string")
            elif hasattr(col, "name"):
                col_names.append(col.name)
                col_types[col.name] = str(col.data_type) if hasattr(col, "data_type") else "string"
        return col_names, col_types
    
    def _gen_polars(self, plan: Dict, schema: Dict) -> str:
        """Generate Python/Polars ETL code"""
        col_names, col_types = self._get_col_info(schema)
        
        lines = [
            "import polars as pl",
            "",
            "# EXTRACT: Load data from source",
            "df = pl.read_csv(input_file)",
            "original_rows = len(df)",
            "print(f'Extracted: {original_rows} rows, {len(df.columns)} columns')",
            ""
        ]
        
        operations = plan.get("operations", [])
        
        if not operations:
            lines.append("# No transformation specified")
            lines.append("print('Data passed through without transformation')")
        else:
            lines.append("# TRANSFORM: Apply transformations")
            
            for idx, op in enumerate(operations):
                op_type = op.get("type", "").lower()
                desc = op.get("description", "")
                
                lines.append(f"")
                lines.append(f"# Step {idx+1}: {desc}")
                
                if op_type == "filter":
                    col = op.get("column") or (op.get("affected_columns", [None])[0])
                    value = op.get("value")
                    operator = op.get("operator", "==")
                    
                    if col and col in col_names and value is not None:
                        col_type = col_types.get(col, "string").lower()
                        is_numeric = any(t in col_type for t in ['int', 'float', 'i64', 'f64'])
                        
                        if is_numeric or isinstance(value, (int, float)):
                            lines.append(f"df = df.filter(pl.col('{col}') {operator} {value})")
                        else:
                            # String comparison
                            if operator == "==":
                                lines.append(f"df = df.filter(pl.col('{col}') == '{value}')")
                            else:
                                lines.append(f"df = df.filter(pl.col('{col}').str.contains('{value}', literal=True))")
                        lines.append(f"print(f'After filter: {{len(df)}} rows')")
                
                elif op_type == "filter_any":
                    value = op.get("value")
                    if value:
                        lines.append(f"# Search for '{value}' in any column")
                        lines.append(f"mask = pl.lit(False)")
                        lines.append(f"for col in df.columns:")
                        lines.append(f"    if df[col].dtype == pl.Utf8:")
                        lines.append(f"        mask = mask | pl.col(col).str.contains('{value}', literal=True)")
                        lines.append(f"df = df.filter(mask)")
                        lines.append(f"print(f'After search filter: {{len(df)}} rows')")
                
                elif op_type == "remove_nulls":
                    cols = op.get("affected_columns", [])
                    if cols:
                        for c in cols:
                            if c in col_names:
                                lines.append(f"df = df.filter(pl.col('{c}').is_not_null())")
                    else:
                        lines.append("# Remove rows with excessive nulls (>50%)")
                        lines.append("total_cols = len(df.columns)")
                        lines.append("df = df.filter(")
                        lines.append("    pl.sum_horizontal([pl.col(c).is_not_null().cast(pl.Int32) for c in df.columns]) > total_cols // 2")
                        lines.append(")")
                    lines.append(f"print(f'After removing nulls: {{len(df)}} rows')")
                
                elif op_type == "remove_duplicates":
                    cols = op.get("affected_columns", [])
                    if cols:
                        valid = [c for c in cols if c in col_names]
                        if valid:
                            lines.append(f"df = df.unique(subset={valid})")
                        else:
                            lines.append("df = df.unique()")
                    else:
                        lines.append("df = df.unique()")
                    lines.append(f"print(f'After removing duplicates: {{len(df)}} rows')")
                
                elif op_type == "sort":
                    cols = op.get("affected_columns", [])
                    if cols and cols[0] in col_names:
                        desc = op.get("descending", False)
                        lines.append(f"df = df.sort('{cols[0]}', descending={desc})")
                        lines.append(f"print('Sorted by {cols[0]}')")
                
                elif op_type == "group_by":
                    group_col = op.get("group_column")
                    agg_col = op.get("agg_column")
                    agg_type = op.get("agg_type", "count")
                    
                    if group_col and group_col in col_names:
                        if agg_col and agg_col in col_names:
                            agg_fn = {"sum": "sum", "count": "count", "mean": "mean", "max": "max", "min": "min"}.get(agg_type, "count")
                            lines.append(f"df = df.group_by('{group_col}').agg(")
                            lines.append(f"    pl.col('{agg_col}').{agg_fn}().alias('{agg_col}_{agg_fn}')")
                            lines.append(")")
                        else:
                            lines.append(f"df = df.group_by('{group_col}').agg(pl.count().alias('count'))")
                        lines.append(f"print(f'After grouping: {{len(df)}} groups')")
                
                elif op_type == "drop_columns":
                    cols = op.get("affected_columns", [])
                    for c in cols:
                        if c in col_names:
                            lines.append(f"df = df.drop('{c}')")
                    lines.append(f"print(f'Columns after drop: {{len(df.columns)}}')")
                
                elif op_type == "select_columns":
                    cols = op.get("affected_columns", [])
                    valid = [c for c in cols if c in col_names]
                    if valid:
                        cols_str = ", ".join([f"'{c}'" for c in valid])
                        lines.append(f"df = df.select([{cols_str}])")
                        lines.append(f"print(f'Selected {{len(df.columns)}} columns')")
                
                elif op_type == "rename_column":
                    cols = op.get("affected_columns", [])
                    new_name = op.get("new_name")
                    if cols and new_name and cols[0] in col_names:
                        lines.append(f"df = df.rename({{'{cols[0]}': '{new_name}'}})")
                        lines.append(f"print('Renamed {cols[0]} to {new_name}')")
                
                elif op_type == "limit":
                    limit = op.get("limit", 100)
                    lines.append(f"df = df.head({limit})")
                    lines.append(f"print(f'Limited to {limit} rows')")
        
        lines.extend([
            "",
            "# LOAD: Save transformed data",
            "df.write_csv(output_file)",
            "final_rows = len(df)",
            "print(f'Loaded: {final_rows} rows, {len(df.columns)} columns')",
            "print(f'Transformation complete! Rows: {original_rows} -> {final_rows}')"
        ])
        
        return "\n".join(lines)

    def _gen_sql(self, plan: Dict, schema: Dict) -> str:
        """Generate SQL code for transformation"""
        col_names, col_types = self._get_col_info(schema)
        
        select_cols = "*"
        where_clauses = []
        group_by = None
        order_by = None
        limit = None
        
        operations = plan.get("operations", [])
        
        for op in operations:
            op_type = op.get("type", "").lower()
            
            if op_type == "filter":
                col = op.get("column") or (op.get("affected_columns", [None])[0])
                value = op.get("value")
                operator = op.get("operator", "=")
                
                if col and value is not None:
                    sql_op = {"==": "=", "!=": "<>"}.get(operator, operator)
                    if isinstance(value, (int, float)):
                        where_clauses.append(f"{col} {sql_op} {value}")
                    else:
                        where_clauses.append(f"{col} {sql_op} '{value}'")
            
            elif op_type == "remove_nulls":
                cols = op.get("affected_columns", [])
                if cols:
                    for c in cols:
                        where_clauses.append(f"{c} IS NOT NULL")
            
            elif op_type == "sort":
                cols = op.get("affected_columns", [])
                if cols:
                    desc = "DESC" if op.get("descending") else "ASC"
                    order_by = f"{cols[0]} {desc}"
            
            elif op_type == "group_by":
                group_col = op.get("group_column")
                agg_col = op.get("agg_column")
                agg_type = op.get("agg_type", "COUNT").upper()
                
                if group_col:
                    group_by = group_col
                    if agg_col:
                        select_cols = f"{group_col}, {agg_type}({agg_col}) as {agg_col}_{agg_type.lower()}"
                    else:
                        select_cols = f"{group_col}, COUNT(*) as count"
            
            elif op_type == "select_columns":
                cols = op.get("affected_columns", [])
                if cols:
                    select_cols = ", ".join(cols)
            
            elif op_type == "limit":
                limit = op.get("limit", 100)
        
        # Build SQL
        sql = f"-- ETL Transformation SQL\nSELECT {select_cols}\nFROM input_data"
        
        if where_clauses:
            sql += f"\nWHERE {' AND '.join(where_clauses)}"
        
        if group_by:
            sql += f"\nGROUP BY {group_by}"
        
        if order_by:
            sql += f"\nORDER BY {order_by}"
        
        if limit:
            sql += f"\nLIMIT {limit}"
        
        return sql
    
    def _gen_pyspark(self, plan: Dict, schema: Dict) -> str:
        """Generate PySpark code for transformation"""
        col_names, col_types = self._get_col_info(schema)
        
        lines = [
            "from pyspark.sql import SparkSession",
            "from pyspark.sql import functions as F",
            "",
            "# Initialize Spark",
            "spark = SparkSession.builder.appName('ETL_Pipeline').getOrCreate()",
            "",
            "# EXTRACT: Load data",
            "df = spark.read.csv(input_file, header=True, inferSchema=True)",
            "original_count = df.count()",
            "print(f'Extracted: {original_count} rows')",
            ""
        ]
        
        operations = plan.get("operations", [])
        
        if operations:
            lines.append("# TRANSFORM: Apply transformations")
            
            for idx, op in enumerate(operations):
                op_type = op.get("type", "").lower()
                desc = op.get("description", "")
                
                lines.append(f"")
                lines.append(f"# Step {idx+1}: {desc}")
                
                if op_type == "filter":
                    col = op.get("column") or (op.get("affected_columns", [None])[0])
                    value = op.get("value")
                    operator = op.get("operator", "==")
                    
                    if col and value is not None:
                        if isinstance(value, (int, float)):
                            lines.append(f"df = df.filter(F.col('{col}') {operator} {value})")
                        else:
                            lines.append(f"df = df.filter(F.col('{col}') == '{value}')")
                
                elif op_type == "remove_nulls":
                    cols = op.get("affected_columns", [])
                    if cols:
                        for c in cols:
                            lines.append(f"df = df.filter(F.col('{c}').isNotNull())")
                    else:
                        lines.append("df = df.dropna()")
                
                elif op_type == "remove_duplicates":
                    lines.append("df = df.dropDuplicates()")
                
                elif op_type == "sort":
                    cols = op.get("affected_columns", [])
                    if cols:
                        desc = op.get("descending", False)
                        if desc:
                            lines.append(f"df = df.orderBy(F.col('{cols[0]}').desc())")
                        else:
                            lines.append(f"df = df.orderBy('{cols[0]}')")
                
                elif op_type == "group_by":
                    group_col = op.get("group_column")
                    agg_col = op.get("agg_column")
                    agg_type = op.get("agg_type", "count")
                    
                    if group_col:
                        if agg_col:
                            agg_fn = {"sum": "sum", "count": "count", "mean": "avg", "max": "max", "min": "min"}.get(agg_type, "count")
                            lines.append(f"df = df.groupBy('{group_col}').agg(F.{agg_fn}('{agg_col}').alias('{agg_col}_{agg_type}'))")
                        else:
                            lines.append(f"df = df.groupBy('{group_col}').count()")
                
                elif op_type == "limit":
                    limit = op.get("limit", 100)
                    lines.append(f"df = df.limit({limit})")
        
        lines.extend([
            "",
            "# LOAD: Save transformed data",
            "df.write.csv(output_file, header=True, mode='overwrite')",
            "final_count = df.count()",
            "print(f'Loaded: {final_count} rows')",
            "",
            "spark.stop()"
        ])
        
        return "\n".join(lines)
