"""
LLM Router
Handles LLM configuration and AI-powered transformations
"""

from fastapi import APIRouter, HTTPException
from ..models.schemas import (
    LLMConfig,
    TransformationRequest,
    TransformationUnderstanding,
    Schema
)
from ..services import LLMService

router = APIRouter(prefix="/api/llm", tags=["LLM"])

llm_service = LLMService()


@router.post("/validate")
async def validate_llm_config(config: LLMConfig):
    """
    Validate LLM configuration and API key
    
    Args:
        config: LLM configuration
        
    Returns:
        Validation result
    """
    try:
        is_valid = await llm_service.validate_api_key(config)
        
        if is_valid:
            return {
                "success": True,
                "valid": True,
                "message": f"{config.provider.upper()} configuration is valid"
            }
        else:
            return {
                "success": False,
                "valid": False,
                "message": f"Failed to validate {config.provider.upper()} configuration"
            }
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/understand")
async def understand_transformation(request: TransformationRequest, config: LLMConfig):
    """
    Generate understanding of transformation instructions
    
    Args:
        request: Transformation request with instructions and schema
        config: LLM configuration
        
    Returns:
        Transformation understanding
    """
    try:
        understanding = await llm_service.generate_transformation_understanding(
            instructions=request.instructions,
            schema=request.schema,
            config=config
        )
        
        return {
            "success": True,
            "understanding": understanding.model_dump(),
            "message": "Successfully analyzed transformation request"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate understanding: {str(e)}")


@router.get("/providers")
async def get_available_providers():
    """
    Get list of available LLM providers
    
    Returns:
        List of providers with their status
    """
    providers = []
    
    # Check Ollama
    ollama_available = await llm_service._check_ollama_connection()
    providers.append({
        "name": "ollama",
        "display_name": "Ollama (Local)",
        "available": ollama_available,
        "requires_api_key": False,
        "models": ["llama2", "codellama", "mistral"]
    })
    
    # GPT
    providers.append({
        "name": "gpt",
        "display_name": "OpenAI GPT",
        "available": True,
        "requires_api_key": True,
        "models": ["gpt-3.5-turbo", "gpt-4"]
    })
    
    # Gemini
    providers.append({
        "name": "gemini",
        "display_name": "Google Gemini",
        "available": True,
        "requires_api_key": True,
        "models": ["gemini-pro"]
    })
    
    return {
        "success": True,
        "providers": providers
    }
