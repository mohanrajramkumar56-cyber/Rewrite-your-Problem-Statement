"""
Data Source Router
Handles file uploads and data source connections
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from ..models.schemas import DataProfile, Schema
from ..services import FileHandlerService, ProfilingService
import polars as pl

router = APIRouter(prefix="/api/source", tags=["Data Source"])

file_handler = FileHandlerService()
profiling_service = ProfilingService()

# Store uploaded data temporarily (in production, use proper storage)
uploaded_data_store = {}


@router.post("/upload/csv")
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload and profile CSV file
    
    Returns:
        Data profile and schema
    """
    try:
        # Read file content
        content = await file.read()
        
        # Save temporarily
        file_path = await file_handler.save_uploaded_file(content, file.filename)
        
        # Read into DataFrame
        df = file_handler.read_csv(file_path)
        
        # Generate profile
        profile = profiling_service.profile_dataframe(df)
        
        # Extract schema
        schema = profiling_service.extract_schema(df)
        
        # Store DataFrame for later use
        session_id = f"session_{len(uploaded_data_store)}"
        uploaded_data_store[session_id] = {
            "dataframe": df,
            "file_path": file_path,
            "filename": file.filename
        }
        
        # Detect high null columns
        high_null_columns = profiling_service.detect_high_null_columns(profile)
        
        return {
            "success": True,
            "session_id": session_id,
            "profile": profile.model_dump(),
            "schema": schema.model_dump(),
            "high_null_columns": high_null_columns,
            "message": f"Successfully uploaded and profiled {file.filename}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process CSV: {str(e)}")


@router.post("/upload/excel")
async def upload_excel(file: UploadFile = File(...)):
    """
    Upload and profile Excel file
    
    Returns:
        Data profile and schema
    """
    try:
        # Read file content
        content = await file.read()
        
        # Save temporarily
        file_path = await file_handler.save_uploaded_file(content, file.filename)
        
        # Read into DataFrame
        df = file_handler.read_excel(file_path)
        
        # Generate profile
        profile = profiling_service.profile_dataframe(df)
        
        # Extract schema
        schema = profiling_service.extract_schema(df)
        
        # Store DataFrame
        session_id = f"session_{len(uploaded_data_store)}"
        uploaded_data_store[session_id] = {
            "dataframe": df,
            "file_path": file_path,
            "filename": file.filename
        }
        
        # Detect high null columns
        high_null_columns = profiling_service.detect_high_null_columns(profile)
        
        return {
            "success": True,
            "session_id": session_id,
            "profile": profile.model_dump(),
            "schema": schema.model_dump(),
            "high_null_columns": high_null_columns,
            "message": f"Successfully uploaded and profiled {file.filename}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process Excel: {str(e)}")


@router.get("/data/{session_id}/preview")
async def get_data_preview(session_id: str, rows: int = 10):
    """
    Get preview of uploaded data
    
    Args:
        session_id: Session identifier
        rows: Number of rows to preview
        
    Returns:
        Preview data
    """
    if session_id not in uploaded_data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    df = uploaded_data_store[session_id]["dataframe"]
    preview = df.head(rows).to_dicts()
    
    return {
        "success": True,
        "preview": preview,
        "total_rows": df.height
    }


@router.delete("/data/{session_id}")
async def cleanup_session(session_id: str):
    """
    Cleanup session data
    
    Args:
        session_id: Session identifier
    """
    if session_id in uploaded_data_store:
        # Cleanup temp file
        file_path = uploaded_data_store[session_id]["file_path"]
        file_handler.cleanup_temp_file(file_path)
        
        # Remove from store
        del uploaded_data_store[session_id]
        
        return {"success": True, "message": "Session cleaned up"}
    
    raise HTTPException(status_code=404, detail="Session not found")
