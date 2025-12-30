"""
Web Content Router - Handle URL scraping and transformation
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import List, Optional
from ..services.web_scraper import WebScraperService
from ..services.web_transformer import WebTransformerService

router = APIRouter(prefix="/api/web", tags=["Web Content"])

scraper = WebScraperService()
transformer = WebTransformerService()


class URLRequest(BaseModel):
    url: HttpUrl
    llm_provider: str
    llm_api_key: Optional[str] = None


class TransformRequest(BaseModel):
    content: str
    source_url: str
    transformation_prompt: str
    llm_provider: str
    llm_api_key: Optional[str] = None


@router.post("/scrape")
async def scrape_url(request: URLRequest):
    """Scrape content from URL"""
    try:
        result = await scraper.scrape_url(str(request.url))
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "url": result["url"],
            "title": result["title"],
            "content": result["content"],
            "word_count": result["word_count"],
            "char_count": result["char_count"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transform")
async def transform_content(request: TransformRequest):
    """Transform scraped content using LLM"""
    try:
        llm_config = {
            "provider": request.llm_provider,
            "api_key": request.llm_api_key
        }
        
        transformed = await transformer.transform(
            content=request.content,
            prompt=request.transformation_prompt,
            llm_config=llm_config
        )
        
        return {
            "success": True,
            "transformed_content": transformed,
            "source_url": request.source_url,
            "word_count": len(transformed.split())
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
