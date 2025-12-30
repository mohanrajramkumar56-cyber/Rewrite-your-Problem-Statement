"""
Validation Router
Handles code validation and confidence scoring
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..models.schemas import ValidationResults, ConfidenceScore, Schema
from ..services import ValidationService

router = APIRouter(prefix="/api/validation", tags=["Validation"])

validation_service = ValidationService()


class CodeValidationRequest(BaseModel):
    """Request for code validation"""
    code: str
    language: str  # 'python' or 'sql'
    schema: Schema


@router.post("/validate")
async def validate_code(request: CodeValidationRequest):
    """
    Validate generated ETL code
    
    Args:
        request: Code validation request
        
    Returns:
        Validation results and confidence score
    """
    try:
        # Validate based on language
        if request.language == "python":
            validation = validation_service.validate_python_code(request.code, request.schema)
        elif request.language == "sql":
            validation = validation_service.validate_sql_code(request.code, request.schema)
        else:
            raise ValueError(f"Unsupported language: {request.language}")
        
        # Compute confidence score
        confidence = validation_service.compute_confidence_score(validation)
        
        return {
            "success": True,
            "validation": validation.model_dump(),
            "confidence_score": confidence.model_dump(),
            "message": "Code validation completed"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Validation failed: {str(e)}")


@router.post("/confidence")
async def compute_confidence(validation: ValidationResults):
    """
    Compute confidence score from validation results
    
    Args:
        validation: Validation results
        
    Returns:
        Confidence score
    """
    try:
        confidence = validation_service.compute_confidence_score(validation)
        
        return {
            "success": True,
            "confidence_score": confidence.model_dump()
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to compute confidence: {str(e)}")
