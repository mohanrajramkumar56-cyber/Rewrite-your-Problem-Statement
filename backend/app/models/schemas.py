"""
Data models and schemas for the ETL Platform
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class ColumnDefinition(BaseModel):
    """Schema column definition"""
    name: str
    data_type: str
    nullable: bool = True


class Schema(BaseModel):
    """Data schema definition"""
    columns: List[ColumnDefinition]


class ColumnProfile(BaseModel):
    """Statistical profile for a single column"""
    name: str
    data_type: str
    null_count: int
    null_percentage: float
    unique_count: int
    sample_values: List[Any]


class DataProfile(BaseModel):
    """Complete data profiling results"""
    row_count: int
    column_count: int
    columns: List[ColumnProfile]
    duplicate_count: int
    duplicate_percentage: float
    sample_rows: List[Dict[str, Any]]


class LLMConfig(BaseModel):
    """LLM provider configuration"""
    provider: Literal['ollama', 'gpt', 'gemini']
    api_key: Optional[str] = None
    model: Optional[str] = None
    is_validated: bool = False


class FileUploadRequest(BaseModel):
    """File upload metadata"""
    filename: str
    file_type: Literal['csv', 'excel']


class TransformationRequest(BaseModel):
    """Natural language transformation request"""
    dataset_id: str
    instructions: str
    mapping_document: Optional[str] = None
    selected_columns: Optional[List[str]] = None  # User-selected columns to keep


class TransformationUnderstanding(BaseModel):
    """AI's understanding of transformation"""
    summary: str
    operations: List[str]
    affected_columns: List[str]


class Operation(BaseModel):
    """Single transformation operation"""
    type: str
    description: str
    affected_columns: List[str]
    is_destructive: bool = False


class TransformationPlan(BaseModel):
    """Complete transformation plan"""
    operations: List[Operation]
    input_schema: Schema
    output_schema: Schema
    estimated_row_change: int
    dropped_columns: List[str]
    added_columns: List[str]
    warnings: List[str]


class SafetyCheck(BaseModel):
    """Safety validation check result"""
    check_name: str
    passed: bool
    message: str
    severity: Literal['info', 'warning', 'error']


class ValidationResults(BaseModel):
    """Code validation results"""
    syntax_valid: bool
    schema_valid: bool
    logic_complete: bool
    safety_checks: List[SafetyCheck]


class ConfidenceScore(BaseModel):
    """ETL confidence scoring"""
    overall: float = Field(ge=0, le=100)
    schema_match: float = Field(ge=0, le=100)
    null_handling: float = Field(ge=0, le=100)
    logic_completeness: float = Field(ge=0, le=100)
    execution_safety: float = Field(ge=0, le=100)
    explanation: str


class GeneratedCode(BaseModel):
    """Generated ETL code with validation"""
    language: Literal['python', 'sql', 'pyspark']
    code: str
    validation_results: ValidationResults
    confidence_score: ConfidenceScore


class ExecutionStatus(BaseModel):
    """Real-time execution status"""
    state: Literal['idle', 'running', 'completed', 'failed']
    progress: float = Field(ge=0, le=100)
    current_operation: str
    rows_processed: int = 0
    execution_time: float = 0.0
    error: Optional[str] = None


class ExecutionResult(BaseModel):
    """Execution completion result"""
    success: bool
    rows_processed: int
    execution_time: float
    output_schema: Schema
    output_preview: List[Dict[str, Any]]
    error: Optional[str] = None


class OutputConfig(BaseModel):
    """Output destination configuration"""
    type: Literal['download', 'database', 'cloud']
    format: Optional[Literal['csv', 'excel', 'parquet']] = None
    destination: Optional[Dict[str, Any]] = None


class ColumnMapping(BaseModel):
    """Source to target column mapping"""
    source_column: str
    target_column: str
    transformation: str
    data_type_change: Optional[str] = None


class Documentation(BaseModel):
    """Auto-generated pipeline documentation"""
    pipeline_id: str
    source_description: str
    target_description: str
    transformation_summary: str
    column_mappings: List[ColumnMapping]
    generated_code: str
    confidence_score: float
    created_at: datetime


class Pipeline(BaseModel):
    """Complete ETL pipeline"""
    id: str
    created_at: datetime
    source_config: Dict[str, Any]
    transformation_instructions: str
    generated_code: Optional[GeneratedCode] = None
    execution_result: Optional[ExecutionResult] = None
    documentation: Optional[str] = None
    version: int = 1


class ErrorResponse(BaseModel):
    """Standardized error response"""
    message: str
    explanation: str
    suggested_actions: List[str]
    technical_details: Optional[str] = None


# Pipeline Request Models
class TransformationPlanRequest(BaseModel):
    """Request to generate transformation plan"""
    dataset_id: str


class CodeGenerationRequest(BaseModel):
    """Request to generate ETL code"""
    dataset_id: str
    language: Literal['python', 'sql', 'pyspark'] = 'python'


class CodeValidationRequest(BaseModel):
    """Request to validate generated code"""
    dataset_id: str


class ExecutionRequest(BaseModel):
    """Request to execute pipeline"""
    dataset_id: str


class DownloadRequest(BaseModel):
    """Request to download results"""
    dataset_id: str
    format: Literal['csv', 'excel', 'parquet']
