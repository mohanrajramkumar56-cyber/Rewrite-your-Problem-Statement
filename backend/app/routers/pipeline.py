"""
Pipeline Router - Stateful ETL Pipeline Management
Handles complete 8-step pipeline with state persistence
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Optional
import uuid
from datetime import datetime
import tempfile
import os
import polars as pl

from ..models.pipeline_state import (
    PipelineState,
    PipelineStep,
    SourceType,
    create_pipeline,
    get_pipeline,
    update_pipeline
)
from ..models.schemas import (
    LLMConfig,
    TransformationRequest,
    TransformationPlanRequest,
    CodeGenerationRequest,
    CodeValidationRequest,
    ExecutionRequest,
    DownloadRequest
)
from ..services.profiling import ProfilingService
from ..services.llm_service import LLMService
from ..services.validation import ValidationService
from ..services.file_handler import FileHandlerService
from ..services.execution import ExecutionService
from ..services.code_generator import CodeGeneratorService

router = APIRouter(prefix="/api/pipeline", tags=["Pipeline"])

# Initialize services
profiling_service = ProfilingService()
llm_service = LLMService()
validation_service = ValidationService()
file_handler = FileHandlerService()
execution_service = ExecutionService()
code_generator = CodeGeneratorService()


@router.post("/create")
async def create_new_pipeline():
    """
    STEP 0 → STEP 1: Create new pipeline and initialize state
    
    Returns:
        Pipeline state with dataset_id
    """
    try:
        dataset_id = str(uuid.uuid4())
        state = create_pipeline(dataset_id)
        state.current_step = PipelineStep.LLM_SELECTION
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "message": "Pipeline created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create pipeline: {str(e)}")


@router.post("/step1/configure-llm")
async def configure_llm(dataset_id: str, config: LLMConfig):
    """
    STEP 1: Configure LLM provider
    
    Args:
        dataset_id: Pipeline identifier
        config: LLM configuration
        
    Returns:
        Updated pipeline state
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        # Validate API key if required
        if config.provider in ["gpt", "gemini"] and not config.api_key:
            raise HTTPException(status_code=400, detail="API key required for this provider")
        
        # Validate connection
        is_valid = await llm_service.validate_api_key(config)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Failed to validate {config.provider} configuration")
        
        # Update state
        state.llm_provider = config.provider
        state.llm_api_key = config.api_key
        state.llm_model = config.model
        state.advance_step()  # Move to STEP 2
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "message": f"{config.provider.upper()} configured successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step2/upload-csv")
async def upload_csv(dataset_id: str, file: UploadFile = File(...)):
    """
    STEP 2: Upload CSV and generate profiling report
    
    Args:
        dataset_id: Pipeline identifier
        file: CSV file
        
    Returns:
        Profiling report with schema
    """
    try:
        print(f"[DEBUG CSV] dataset_id={dataset_id}, file type={type(file)}, filename={file.filename}")
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UPLOAD.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Save file
        print(f"[DEBUG CSV] Calling save_uploaded_file...")
        file_path = await file_handler.save_uploaded_file(file, dataset_id)
        print(f"[DEBUG CSV] File saved to {file_path}")
        
        # Profile data using Polars
        print(f"[DEBUG CSV] Profiling CSV...")
        profile = await profiling_service.profile_csv(file_path)
        print(f"[DEBUG CSV] Profile complete")
        
        # Update state
        state.source_type = SourceType.CSV
        state.source_file_path = file_path
        state.raw_schema = profile["schema"]
        state.profiling_report = profile["profile"]
        state.advance_step()  # Move to STEP 3
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "schema": profile["schema"],
            "profile": profile["profile"],
            "message": "Data profiled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Upload failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step2/upload-excel")
async def upload_excel(dataset_id: str, file: UploadFile = File(...)):
    """
    STEP 2: Upload Excel and generate profiling report
    
    Args:
        dataset_id: Pipeline identifier
        file: Excel file
        
    Returns:
        Profiling report with schema
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UPLOAD.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Save file
        file_path = await file_handler.save_uploaded_file(file, dataset_id)
        
        # Profile data using Polars
        profile = await profiling_service.profile_excel(file_path)
        
        # Update state
        state.source_type = SourceType.EXCEL
        state.source_file_path = file_path
        state.raw_schema = profile["schema"]
        state.profiling_report = profile["profile"]
        state.advance_step()  # Move to STEP 3
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "schema": profile["schema"],
            "profile": profile["profile"],
            "message": "Data profiled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Upload failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step2/connect-database")
async def connect_database(dataset_id: str, connection_string: str, query: str):
    """
    STEP 2: Connect to database and load data
    
    Args:
        dataset_id: Pipeline identifier
        connection_string: Database connection string
        query: SQL query to fetch data
        
    Returns:
        Profiling report with schema
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UPLOAD.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Execute query and load into Polars
        import duckdb
        conn = duckdb.connect()
        df = conn.execute(query).pl()
        conn.close()
        
        # Save to temp file
        temp_path = os.path.join(tempfile.gettempdir(), f"etl_{dataset_id}_db.csv")
        df.write_csv(temp_path)
        
        # Profile data
        profile = profiling_service.profile_dataframe(df)
        schema = profiling_service.extract_schema(df)
        
        # Update state
        state.source_type = SourceType.DATABASE
        state.source_file_path = temp_path
        state.raw_schema = schema.model_dump()
        state.profiling_report = profile.model_dump()
        state.advance_step()
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "schema": schema.model_dump(),
            "profile": profile.model_dump(),
            "message": "Database data profiled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Database connection failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step2/connect-cloud")
async def connect_cloud(dataset_id: str, cloud_path: str, cloud_type: str):
    """
    STEP 2: Connect to cloud storage and load data
    
    Args:
        dataset_id: Pipeline identifier
        cloud_path: Path to cloud file (s3://, gs://, etc.)
        cloud_type: Cloud provider (s3, gcs, azure)
        
    Returns:
        Profiling report with schema
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UPLOAD.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Load from cloud using Polars
        if cloud_path.endswith('.csv'):
            df = pl.read_csv(cloud_path)
        elif cloud_path.endswith('.parquet'):
            df = pl.read_parquet(cloud_path)
        else:
            raise ValueError("Unsupported cloud file format. Use CSV or Parquet.")
        
        # Save to temp file
        temp_path = os.path.join(tempfile.gettempdir(), f"etl_{dataset_id}_cloud.csv")
        df.write_csv(temp_path)
        
        # Profile data
        profile = profiling_service.profile_dataframe(df)
        schema = profiling_service.extract_schema(df)
        
        # Update state
        state.source_type = SourceType.CLOUD
        state.source_file_path = temp_path
        state.raw_schema = schema.model_dump()
        state.profiling_report = profile.model_dump()
        state.advance_step()
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "schema": schema.model_dump(),
            "profile": profile.model_dump(),
            "message": "Cloud data profiled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Cloud connection failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step2/scrape-url")
async def scrape_url(dataset_id: str, url: str):
    """
    STEP 2: Scrape data from URL
    
    Args:
        dataset_id: Pipeline identifier
        url: URL to scrape
        
    Returns:
        Profiling report with schema
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UPLOAD.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Try to read as CSV from URL
        try:
            df = pl.read_csv(url)
        except:
            # If not CSV, try HTML tables
            import pandas as pd
            tables = pd.read_html(url)
            if not tables:
                raise ValueError("No tables found at URL")
            df = pl.from_pandas(tables[0])
        
        # Save to temp file
        temp_path = os.path.join(tempfile.gettempdir(), f"etl_{dataset_id}_url.csv")
        df.write_csv(temp_path)
        
        # Profile data
        profile = profiling_service.profile_dataframe(df)
        schema = profiling_service.extract_schema(df)
        
        # Update state
        state.source_type = SourceType.URL
        state.source_file_path = temp_path
        state.raw_schema = schema.model_dump()
        state.profiling_report = profile.model_dump()
        state.advance_step()
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "current_step": state.current_step.value,
            "schema": schema.model_dump(),
            "profile": profile.model_dump(),
            "message": "URL data profiled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"URL scraping failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step3/ai-understand-data")
async def ai_understand_data(dataset_id: str):
    """
    STEP 3: AI explains the dataset in plain English
    This happens BEFORE user gives transformation instructions
    
    Args:
        dataset_id: Pipeline identifier
        
    Returns:
        AI explanation of dataset quality and structure
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UNDERSTANDING.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Get AI understanding of dataset
        llm_config = LLMConfig(
            provider=state.llm_provider,
            api_key=state.llm_api_key,
            model=state.llm_model
        )
        
        data_understanding = await llm_service.generate_data_understanding(
            schema=state.raw_schema,
            profiling=state.profiling_report,
            config=llm_config
        )
        
        # Store in state but don't advance step yet (user hasn't given instructions)
        state.ai_understanding = {"data_analysis": data_understanding}
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "data_understanding": data_understanding,
            "message": "Dataset analyzed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Data understanding failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step3/understand")
async def understand_transformation(request: TransformationRequest):
    """
    STEP 3 (continued): AI understands user transformation intent
    This happens AFTER user describes what they want
    
    Args:
        request: Transformation instructions
        
    Returns:
        AI understanding in plain English
    """
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.DATA_UNDERSTANDING.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Get AI understanding with schema context
        llm_config = LLMConfig(
            provider=state.llm_provider,
            api_key=state.llm_api_key,
            model=state.llm_model
        )
        
        understanding = await llm_service.generate_understanding(
            instructions=request.instructions,
            schema=state.raw_schema,
            profiling=state.profiling_report,
            config=llm_config,
            mapping_document=request.mapping_document,
            selected_columns=request.selected_columns  # Pass selected columns
        )
        
        # Check if clarification is needed
        if understanding.get("needs_clarification"):
            return {
                "success": False,
                "needs_clarification": True,
                "message": understanding.get("message", "Please provide more details"),
                "suggestions": understanding.get("suggestions", []),
                "dataset_id": request.dataset_id
            }
        
        # Update state
        state.user_intent = request.instructions
        state.ai_understanding = understanding
        state.selected_columns = request.selected_columns  # Store selected columns
        state.advance_step()  # Move to STEP 4
        update_pipeline(request.dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": request.dataset_id,
            "current_step": state.current_step.value,
            "understanding": understanding,
            "message": "Transformation understood successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Understanding failed: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step4/generate-plan")
async def generate_transformation_plan(request: TransformationPlanRequest):
    """
    STEP 4: Generate detailed transformation plan (NO CODE YET)
    
    Args:
        request: Plan generation request
        
    Returns:
        Transformation plan with expected changes
    """
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.TRANSFORMATION_PLAN.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Generate plan from understanding
        llm_config = LLMConfig(
            provider=state.llm_provider,
            api_key=state.llm_api_key,
            model=state.llm_model
        )
        
        plan = await llm_service.generate_plan(
            understanding=state.ai_understanding,
            schema=state.raw_schema,
            config=llm_config
        )
        
        # Update state
        state.transformation_plan = plan
        state.advance_step()  # Move to STEP 5
        update_pipeline(request.dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": request.dataset_id,
            "current_step": state.current_step.value,
            "plan": plan,
            "message": "Transformation plan generated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Plan generation failed: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step5/generate-code")
async def generate_code(request: CodeGenerationRequest):
    """
    STEP 5: Generate validated ETL code
    
    Args:
        request: Code generation request
        
    Returns:
        Generated code with validation
    """
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.CODE_GENERATION.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Generate code from plan
        code = await code_generator.generate_code(
            plan=state.transformation_plan,
            schema=state.raw_schema,
            language=request.language
        )
        
        # Update state
        state.generated_code = code
        state.code_language = request.language
        state.advance_step()  # Move to STEP 6
        update_pipeline(request.dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": request.dataset_id,
            "current_step": state.current_step.value,
            "code": code,
            "language": request.language,
            "message": "Code generated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Code generation failed: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step6/validate")
async def validate_code(request: CodeValidationRequest):
    """
    STEP 6: Comprehensive code validation with confidence scoring
    
    Args:
        request: Validation request
        
    Returns:
        Detailed validation report with confidence score
    """
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.CODE_VALIDATION.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Perform comprehensive validation
        validation_report = await validation_service.validate_comprehensive(
            code=state.generated_code,
            language=state.code_language,
            input_schema=state.raw_schema,
            plan=state.transformation_plan,
            profiling=state.profiling_report
        )
        
        # Update state
        state.validation_report = validation_report.model_dump()
        state.validation_passed = validation_report.passed
        state.advance_step()  # Move to STEP 7
        update_pipeline(request.dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": request.dataset_id,
            "current_step": state.current_step.value,
            "validation_report": validation_report.model_dump(),
            "message": "Code validated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Validation failed: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step7/execute")
async def execute_pipeline(request: ExecutionRequest):
    """
    STEP 7: Execute transformation
    
    Args:
        request: Execution request
        
    Returns:
        Execution results
    """
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.EXECUTION.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Execute transformation
        result = await execution_service.execute(
            code=state.generated_code,
            language=state.code_language,
            file_path=state.source_file_path,
            dataset_id=request.dataset_id
        )
        
        # Update state
        state.execution_result = result
        state.advance_step()  # Move to STEP 8
        update_pipeline(request.dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": request.dataset_id,
            "current_step": state.current_step.value,
            "result": result,
            "message": "Pipeline executed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Execution failed: {str(e)}")
            state.execution_logs.append(f"ERROR: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step8/download")
async def download_result(request: DownloadRequest):
    """
    STEP 8: Download transformed data
    
    Args:
        request: Download request
        
    Returns:
        File download
    """
    from fastapi.responses import FileResponse
    
    try:
        state = get_pipeline(request.dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.OUTPUT.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Generate download file
        file_path = await file_handler.export_result(
            dataset_id=request.dataset_id,
            format=request.format,
            output_path=state.execution_result["output_file_path"]
        )
        
        # Update state
        state.output_format = request.format
        update_pipeline(request.dataset_id, state)
        
        # Return actual file for download
        filename = f"transformed_data_{request.dataset_id[:8]}.{request.format}"
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type="application/octet-stream"
        )
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(request.dataset_id)
        if state:
            state.add_error(f"Download failed: {str(e)}")
            update_pipeline(request.dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step8/push-to-database")
async def push_to_database(dataset_id: str, connection_string: str, table_name: str):
    """
    STEP 8 (Alternative): Push transformed data back to database
    
    Args:
        dataset_id: Pipeline identifier
        connection_string: Database connection string
        table_name: Target table name
        
    Returns:
        Success confirmation
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.OUTPUT.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Read output file
        output_file = state.execution_result["output_file_path"]
        df = pl.read_csv(output_file)
        
        # Push to database using DuckDB
        import duckdb
        conn = duckdb.connect()
        conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM df")
        conn.execute(f"COPY {table_name} TO '{connection_string}' (FORMAT PARQUET)")
        conn.close()
        
        # Update state
        state.output_destination = f"database:{table_name}"
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "table_name": table_name,
            "rows_pushed": len(df),
            "message": f"Data pushed to {table_name} successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Database push failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step8/push-to-cloud")
async def push_to_cloud(dataset_id: str, cloud_path: str, cloud_type: str):
    """
    STEP 8 (Alternative): Push transformed data to cloud storage
    
    Args:
        dataset_id: Pipeline identifier
        cloud_path: Cloud destination path (s3://, gs://, etc.)
        cloud_type: Cloud provider (s3, gcs, azure)
        
    Returns:
        Success confirmation
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        if not state.can_access_step(PipelineStep.OUTPUT.value):
            raise HTTPException(status_code=400, detail="Complete previous steps first")
        
        # Read output file
        output_file = state.execution_result["output_file_path"]
        df = pl.read_csv(output_file)
        
        # Push to cloud (simplified - in production use proper cloud SDKs)
        if cloud_path.endswith('.parquet'):
            df.write_parquet(cloud_path)
        else:
            df.write_csv(cloud_path)
        
        # Update state
        state.output_destination = f"cloud:{cloud_path}"
        update_pipeline(dataset_id, state)
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "cloud_path": cloud_path,
            "rows_pushed": len(df),
            "message": f"Data pushed to cloud successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        state = get_pipeline(dataset_id)
        if state:
            state.add_error(f"Cloud push failed: {str(e)}")
            update_pipeline(dataset_id, state)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/step9/generate-documentation")
async def generate_documentation(dataset_id: str):
    """
    STEP 9: Generate auto-documentation
    
    Args:
        dataset_id: Pipeline identifier
        
    Returns:
        Generated documentation
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        # Convert state objects to dicts for documentation
        exec_result_dict = state.execution_result if isinstance(state.execution_result, dict) else (state.execution_result.model_dump() if state.execution_result else None)
        validation_dict = state.validation_report if isinstance(state.validation_report, dict) else (state.validation_report.model_dump() if state.validation_report else None)
        raw_schema_dict = state.raw_schema if isinstance(state.raw_schema, dict) else (state.raw_schema.model_dump() if state.raw_schema else None)
        transformation_plan_dict = state.transformation_plan if isinstance(state.transformation_plan, dict) else (state.transformation_plan.model_dump() if state.transformation_plan else None)
        
        # Generate documentation
        doc = {
            "pipeline_id": dataset_id,
            "created_at": state.created_at.isoformat(),
            "source": {
                "type": state.source_type,
                "file_path": state.source_file_path
            },
            "schema": {
                "input": raw_schema_dict,
                "output": exec_result_dict.get("output_schema") if exec_result_dict else None
            },
            "transformation": {
                "user_intent": state.user_intent,
                "ai_understanding": state.ai_understanding,
                "plan": transformation_plan_dict,
                "code": state.generated_code,
                "language": state.code_language
            },
            "validation": {
                "report": validation_dict,
                "passed": state.validation_passed
            },
            "execution": {
                "result": exec_result_dict,
                "logs": state.execution_logs
            },
            "output": {
                "format": state.output_format
            },
            "llm_config": {
                "provider": state.llm_provider,
                "model": state.llm_model
            }
        }
        
        # Generate markdown documentation
        markdown = f"""# ETL Pipeline Documentation

## Pipeline Information
- **Pipeline ID**: {dataset_id}
- **Created**: {state.created_at.isoformat()}
- **LLM Provider**: {state.llm_provider}
- **LLM Model**: {state.llm_model or 'default'}

## Data Source
- **Type**: {state.source_type}
- **File**: {state.source_file_path}

## Input Schema
{_format_schema(raw_schema_dict)}

## Transformation
### User Intent
{state.user_intent or 'N/A'}

### AI Understanding
{_format_understanding(state.ai_understanding)}

### Transformation Plan
{_format_plan(transformation_plan_dict)}

## Generated Code
```{state.code_language or 'python'}
{state.generated_code or 'N/A'}
```

## Validation
- **Confidence Score**: {validation_dict.get('overall_confidence', 0) if validation_dict else 0}%
- **Passed**: {state.validation_passed}

## Execution
- **Rows Processed**: {exec_result_dict.get('rows_processed', 0) if exec_result_dict else 0}
- **Execution Time**: {exec_result_dict.get('execution_time', 0) if exec_result_dict else 0}s

## Output
- **Format**: {state.output_format or 'N/A'}

---
*Generated automatically by AI-Powered ETL Platform*
"""
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "documentation": doc,
            "markdown": markdown,
            "message": "Documentation generated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _format_schema(schema):
    """Format schema for documentation"""
    if not schema or not isinstance(schema, dict):
        return "N/A"
    
    columns = schema.get("columns", [])
    if not columns:
        return "N/A"
    
    lines = ["| Column | Type | Nullable |", "|--------|------|----------|"]
    for col in columns:
        name = col.get("name", "unknown")
        dtype = col.get("data_type", "unknown")
        nullable = col.get("nullable", True)
        lines.append(f"| {name} | {dtype} | {nullable} |")
    
    return "\n".join(lines)


def _format_understanding(understanding):
    """Format understanding for documentation"""
    if not understanding or not isinstance(understanding, dict):
        return "N/A"
    
    summary = understanding.get("summary", "N/A")
    operations = understanding.get("operations", [])
    
    lines = [f"**Summary**: {summary}", "", "**Operations**:"]
    for i, op in enumerate(operations, 1):
        lines.append(f"{i}. {op}")
    
    return "\n".join(lines)


def _format_plan(plan):
    """Format plan for documentation"""
    if not plan or not isinstance(plan, dict):
        return "N/A"
    
    operations = plan.get("operations", [])
    warnings = plan.get("warnings", [])
    
    lines = ["**Operations**:"]
    for i, op in enumerate(operations, 1):
        desc = op.get("description", "Unknown operation")
        lines.append(f"{i}. {desc}")
    
    if warnings:
        lines.append("", "**Warnings**:")
        for warning in warnings:
            lines.append(f"- {warning}")
    
    return "\n".join(lines)


@router.get("/state/{dataset_id}")
async def get_pipeline_state(dataset_id: str):
    """
    Get current pipeline state
    
    Args:
        dataset_id: Pipeline identifier
        
    Returns:
        Complete pipeline state
    """
    try:
        state = get_pipeline(dataset_id)
        if not state:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        return {
            "success": True,
            "state": state.model_dump(),
            "message": "Pipeline state retrieved"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
