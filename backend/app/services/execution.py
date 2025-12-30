"""
Execution Service
Executes validated ETL code using Polars or DuckDB
"""

import polars as pl
import duckdb
import time
from typing import Dict, Any
from pathlib import Path


class ExecutionService:
    """Execute ETL transformations"""
    
    def __init__(self):
        # Use relative path from backend directory
        self.output_dir = Path("data/output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    async def execute(
        self,
        code: str,
        language: str,
        file_path: str,
        dataset_id: str
    ) -> Dict[str, Any]:
        """
        Execute transformation code
        
        Args:
            code: Generated ETL code
            language: Code language (python/sql/pyspark)
            file_path: Input file path
            dataset_id: Pipeline identifier
            
        Returns:
            Execution result
        """
        start_time = time.time()
        
        try:
            if language == "python":
                result = await self._execute_polars(code, file_path, dataset_id)
            elif language == "sql":
                result = await self._execute_duckdb(code, file_path, dataset_id)
            elif language == "pyspark":
                raise ValueError("PySpark execution not supported locally. Export code instead.")
            else:
                raise ValueError(f"Unsupported language: {language}")
            
            execution_time = time.time() - start_time
            result["execution_time"] = execution_time
            result["success"] = True
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "success": False,
                "error": str(e),
                "execution_time": execution_time,
                "rows_processed": 0
            }
    
    async def _execute_polars(
        self,
        code: str,
        file_path: str,
        dataset_id: str
    ) -> Dict[str, Any]:
        """Execute Python/Polars code"""
        
        # Create execution context
        context = {
            "pl": pl,
            "input_file": file_path,
            "output_file": str(self.output_dir / f"{dataset_id}_output.csv")
        }
        
        # Execute code
        exec(code, context)
        
        # Read output
        output_df = pl.read_csv(context["output_file"])
        
        # Get schema
        schema = {
            "columns": [
                {
                    "name": col,
                    "data_type": str(output_df[col].dtype),
                    "nullable": True
                }
                for col in output_df.columns
            ]
        }
        
        # Get preview
        preview = output_df.head(5).to_dicts()
        
        return {
            "rows_processed": len(output_df),
            "output_schema": schema,
            "output_preview": preview,
            "output_file_path": context["output_file"]
        }
    
    async def _execute_duckdb(
        self,
        sql: str,
        file_path: str,
        dataset_id: str
    ) -> Dict[str, Any]:
        """Execute SQL using DuckDB"""
        
        conn = duckdb.connect()
        
        # Register input file
        conn.execute(f"CREATE TABLE input_data AS SELECT * FROM read_csv_auto('{file_path}')")
        
        # Execute SQL
        result = conn.execute(sql).fetchdf()
        
        # Save output
        output_file = str(self.output_dir / f"{dataset_id}_output.csv")
        result.to_csv(output_file, index=False)
        
        # Get schema
        schema = {
            "columns": [
                {
                    "name": col,
                    "data_type": str(result[col].dtype),
                    "nullable": True
                }
                for col in result.columns
            ]
        }
        
        # Get preview
        preview = result.head(5).to_dict('records')
        
        conn.close()
        
        return {
            "rows_processed": len(result),
            "output_schema": schema,
            "output_preview": preview,
            "output_file_path": output_file
        }
