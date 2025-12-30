"""
Data Profiling Service
Analyzes data and generates comprehensive profiles
"""

import polars as pl
from typing import List, Dict, Any
from ..models.schemas import DataProfile, ColumnProfile, Schema, ColumnDefinition


class ProfilingService:
    """Service for data profiling and analysis"""
    
    async def profile_csv(self, file_path: str) -> Dict[str, Any]:
        """
        Profile CSV file
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            Dict with schema and profile
        """
        df = pl.read_csv(file_path, infer_schema_length=1000)
        schema = self.extract_schema(df)
        profile = self.profile_dataframe(df)
        
        return {
            "schema": schema.model_dump(),
            "profile": profile.model_dump()
        }
    
    async def profile_excel(self, file_path: str) -> Dict[str, Any]:
        """
        Profile Excel file
        
        Args:
            file_path: Path to Excel file
            
        Returns:
            Dict with schema and profile
        """
        df = pl.read_excel(file_path)
        schema = self.extract_schema(df)
        profile = self.profile_dataframe(df)
        
        return {
            "schema": schema.model_dump(),
            "profile": profile.model_dump()
        }
    
    def profile_dataframe(self, df: pl.DataFrame) -> DataProfile:
        """
        Generate comprehensive data profile
        
        Args:
            df: Polars DataFrame to profile
            
        Returns:
            DataProfile with complete statistics
        """
        row_count = df.height
        column_count = df.width
        
        # Profile each column
        column_profiles = []
        for col_name in df.columns:
            column_profiles.append(self._profile_column(df, col_name, row_count))
        
        # Detect duplicates
        duplicate_count = df.height - df.unique().height
        duplicate_percentage = (duplicate_count / row_count * 100) if row_count > 0 else 0.0
        
        # Get sample rows (INCREASED TO 10 ROWS)
        sample_rows = df.head(10).to_dicts()
        
        return DataProfile(
            row_count=row_count,
            column_count=column_count,
            columns=column_profiles,
            duplicate_count=duplicate_count,
            duplicate_percentage=round(duplicate_percentage, 2),
            sample_rows=sample_rows
        )
    
    def _profile_column(self, df: pl.DataFrame, col_name: str, total_rows: int) -> ColumnProfile:
        """Profile a single column"""
        col = df[col_name]
        
        # Get data type
        data_type = str(col.dtype)
        
        # Count nulls
        null_count = col.null_count()
        null_percentage = (null_count / total_rows * 100) if total_rows > 0 else 0.0
        
        # Count unique values
        unique_count = col.n_unique()
        
        # Get sample values (INCREASED TO 10 non-null unique values)
        sample_values = (
            col.drop_nulls()
            .unique()
            .head(10)
            .to_list()
        )
        
        return ColumnProfile(
            name=col_name,
            data_type=data_type,
            null_count=null_count,
            null_percentage=round(null_percentage, 2),
            unique_count=unique_count,
            sample_values=sample_values
        )
    
    def extract_schema(self, df: pl.DataFrame) -> Schema:
        """
        Extract schema from DataFrame
        
        Args:
            df: Polars DataFrame
            
        Returns:
            Schema object with column definitions
        """
        columns = []
        for col_name in df.columns:
            col = df[col_name]
            columns.append(
                ColumnDefinition(
                    name=col_name,
                    data_type=str(col.dtype),
                    nullable=col.null_count() > 0
                )
            )
        
        return Schema(columns=columns)
    
    def detect_high_null_columns(self, profile: DataProfile, threshold: float = 20.0) -> List[str]:
        """
        Detect columns with high null percentages
        
        Args:
            profile: Data profile
            threshold: Null percentage threshold (default 20%)
            
        Returns:
            List of column names with high null percentages
        """
        return [
            col.name
            for col in profile.columns
            if col.null_percentage > threshold
        ]
