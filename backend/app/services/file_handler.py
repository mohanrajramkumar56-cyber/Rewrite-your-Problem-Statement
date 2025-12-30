"""
File Handler Service
Handles file uploads and reading for CSV and Excel files
"""

import polars as pl
from pathlib import Path
from typing import Optional
import tempfile
import os


class FileHandlerService:
    """Service for handling file uploads and reading"""
    
    def __init__(self):
        self.temp_dir = tempfile.gettempdir()
    
    async def save_uploaded_file(self, file, dataset_id: str) -> str:
        """
        Save uploaded file to temporary directory
        
        Args:
            file: UploadFile object
            dataset_id: Pipeline identifier
            
        Returns:
            Path to saved file
        """
        # Create temp file path
        file_path = os.path.join(self.temp_dir, f"etl_{dataset_id}_{file.filename}")
        
        # Read and write file
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        return file_path
    
    async def export_result(self, dataset_id: str, format: str, output_path: str) -> str:
        """
        Export result file in requested format
        
        Args:
            dataset_id: Pipeline identifier
            format: Output format (csv/excel/parquet)
            output_path: Path to transformed data
            
        Returns:
            Path to exported file
        """
        # Read transformed data
        df = pl.read_csv(output_path)
        
        # Export in requested format
        export_path = os.path.join(self.temp_dir, f"etl_{dataset_id}_export.{format}")
        
        if format == "csv":
            df.write_csv(export_path)
        elif format == "excel":
            df.write_excel(export_path)
        elif format == "parquet":
            df.write_parquet(export_path)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return export_path
    
    def read_csv(self, file_path: str) -> pl.DataFrame:
        """
        Read CSV file into Polars DataFrame
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            Polars DataFrame
        """
        try:
            df = pl.read_csv(file_path, infer_schema_length=1000)
            return df
        except Exception as e:
            raise ValueError(f"Failed to read CSV file: {str(e)}")
    
    def read_excel(self, file_path: str, sheet_name: Optional[str] = None) -> pl.DataFrame:
        """
        Read Excel file into Polars DataFrame
        
        Args:
            file_path: Path to Excel file
            sheet_name: Sheet name (default: first sheet)
            
        Returns:
            Polars DataFrame
        """
        try:
            # Polars can read Excel directly
            df = pl.read_excel(file_path, sheet_name=sheet_name)
            return df
        except Exception as e:
            raise ValueError(f"Failed to read Excel file: {str(e)}")
    
    def export_csv(self, df: pl.DataFrame, output_path: str) -> str:
        """
        Export DataFrame to CSV
        
        Args:
            df: Polars DataFrame
            output_path: Output file path
            
        Returns:
            Path to exported file
        """
        df.write_csv(output_path)
        return output_path
    
    def export_excel(self, df: pl.DataFrame, output_path: str) -> str:
        """
        Export DataFrame to Excel
        
        Args:
            df: Polars DataFrame
            output_path: Output file path
            
        Returns:
            Path to exported file
        """
        df.write_excel(output_path)
        return output_path
    
    def export_parquet(self, df: pl.DataFrame, output_path: str) -> str:
        """
        Export DataFrame to Parquet
        
        Args:
            df: Polars DataFrame
            output_path: Output file path
            
        Returns:
            Path to exported file
        """
        df.write_parquet(output_path)
        return output_path
    
    def cleanup_temp_file(self, file_path: str) -> None:
        """
        Remove temporary file
        
        Args:
            file_path: Path to file to remove
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Warning: Failed to cleanup temp file {file_path}: {e}")
