"""
Pipeline State Management
Maintains stateful ETL pipeline across all steps
"""

from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class SourceType(str, Enum):
    CSV = "csv"
    EXCEL = "excel"
    DATABASE = "database"
    CLOUD = "cloud"
    URL = "url"


class PipelineStep(int, Enum):
    LANDING = 0
    LLM_SELECTION = 1
    DATA_UPLOAD = 2
    DATA_UNDERSTANDING = 3
    TRANSFORMATION_PLAN = 4
    CODE_GENERATION = 5
    CODE_VALIDATION = 6
    EXECUTION = 7
    OUTPUT = 8


class ColumnInfo(BaseModel):
    name: str
    data_type: str
    nullable: bool
    null_count: int = 0
    null_percentage: float = 0.0
    unique_count: int = 0
    sample_values: List[Any] = []


class Schema(BaseModel):
    columns: List[ColumnInfo]
    total_columns: int = 0
    
    def model_post_init(self, __context):
        self.total_columns = len(self.columns)


class ProfilingReport(BaseModel):
    row_count: int
    column_count: int
    columns: List[ColumnInfo]
    duplicate_count: int
    duplicate_percentage: float
    sample_rows: List[Dict[str, Any]]
    profiling_time: float
    file_size_mb: float = 0.0


class TransformationPlan(BaseModel):
    operations: List[Dict[str, Any]]
    input_schema: Schema
    output_schema: Schema
    estimated_row_change: int
    dropped_columns: List[str]
    added_columns: List[str]
    warnings: List[str]


class ValidationReport(BaseModel):
    schema_match_score: float
    null_handling_score: float
    logic_completeness_score: float
    execution_safety_score: float
    overall_confidence: float
    explanation: str
    issues: List[str]
    warnings: List[str]
    passed: bool


class ExecutionResult(BaseModel):
    success: bool
    rows_processed: int
    execution_time: float
    output_schema: Schema
    output_preview: List[Dict[str, Any]]
    error: Optional[str] = None
    output_file_path: Optional[str] = None


class PipelineState(BaseModel):
    """
    Complete pipeline state - NEVER RESET during pipeline execution
    """
    # Core identifiers
    dataset_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Current step tracking
    current_step: PipelineStep = PipelineStep.LANDING
    completed_steps: List[int] = []
    
    # Step 1: LLM Configuration
    llm_provider: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    
    # Step 2: Data Source
    source_type: Optional[SourceType] = None
    source_file_path: Optional[str] = None
    source_connection_string: Optional[str] = None
    raw_schema: Optional[Schema] = None
    profiling_report: Optional[ProfilingReport] = None
    selected_columns: Optional[List[str]] = None  # User-selected columns from Step 3
    
    # Step 3: Data Understanding
    user_intent: Optional[str] = None
    ai_understanding: Optional[Dict[str, Any]] = None
    understanding_confirmed: bool = False
    
    # Step 4: Transformation Plan
    transformation_plan: Optional[TransformationPlan] = None
    plan_confirmed: bool = False
    
    # Step 5: Code Generation
    generated_code: Optional[str] = None
    code_language: Optional[str] = None
    code_comments: Optional[str] = None
    
    # Step 6: Validation
    validation_report: Optional[ValidationReport] = None
    validation_passed: bool = False
    
    # Step 7: Execution
    execution_result: Optional[ExecutionResult] = None
    execution_logs: List[str] = []
    
    # Step 8: Output
    output_format: Optional[str] = None
    output_destination: Optional[str] = None
    documentation: Optional[str] = None
    
    # Error tracking
    errors: List[str] = []
    warnings: List[str] = []
    
    def advance_step(self):
        """Move to next step and mark current as completed"""
        if self.current_step.value not in self.completed_steps:
            self.completed_steps.append(self.current_step.value)
        self.current_step = PipelineStep(self.current_step.value + 1)
        self.updated_at = datetime.now()
    
    def can_access_step(self, step: int) -> bool:
        """Check if user can access a specific step"""
        # Can always access current step or previous steps
        return step <= self.current_step.value
    
    def add_error(self, error: str):
        """Add error without resetting pipeline"""
        self.errors.append(f"[{datetime.now().isoformat()}] {error}")
        self.updated_at = datetime.now()
    
    def add_warning(self, warning: str):
        """Add warning"""
        self.warnings.append(f"[{datetime.now().isoformat()}] {warning}")
        self.updated_at = datetime.now()


# In-memory storage for pipeline states (in production, use Redis or database)
_pipeline_states: Dict[str, PipelineState] = {}


def create_pipeline(dataset_id: str) -> PipelineState:
    """Create new pipeline state"""
    state = PipelineState(dataset_id=dataset_id)
    _pipeline_states[dataset_id] = state
    return state


def get_pipeline(dataset_id: str) -> Optional[PipelineState]:
    """Get existing pipeline state"""
    return _pipeline_states.get(dataset_id)


def update_pipeline(dataset_id: str, state: PipelineState) -> PipelineState:
    """Update pipeline state"""
    state.updated_at = datetime.now()
    _pipeline_states[dataset_id] = state
    return state


def delete_pipeline(dataset_id: str):
    """Delete pipeline state"""
    if dataset_id in _pipeline_states:
        del _pipeline_states[dataset_id]


def list_pipelines() -> List[PipelineState]:
    """List all pipeline states"""
    return list(_pipeline_states.values())
