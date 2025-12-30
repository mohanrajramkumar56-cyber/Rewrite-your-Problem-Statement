"""
AI-Driven No-Code ETL Automation Platform - Backend
Main FastAPI application entry point
"""

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.routers import data_source_router, llm_router, validation_router
from app.routers.pipeline import router as pipeline_router
from app.routers.web_content import router as web_content_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown events"""
    # Startup
    print("🚀 ETL Platform Backend Starting...")
    print("📊 Polars: Ready")
    print("🦆 DuckDB: Ready")
    print("🤖 LLM Services: Ready")
    yield
    # Shutdown
    print("👋 ETL Platform Backend Shutting Down...")

app = FastAPI(
    title="AI-Driven ETL Platform API",
    description="No-code ETL automation with AI-powered transformations",
    version="1.0.0",
    lifespan=lifespan
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request, call_next):
    print(f"[REQUEST] {request.method} {request.url.path}")
    try:
        response = await call_next(request)
        print(f"[RESPONSE] {response.status_code}")
        return response
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {str(e)}")
        raise

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(pipeline_router)
app.include_router(web_content_router)
app.include_router(data_source_router)
app.include_router(llm_router)
app.include_router(validation_router)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "AI-Driven ETL Platform API",
        "version": "1.0.0",
        "endpoints": {
            "data_source": "/api/source",
            "llm": "/api/llm",
            "validation": "/api/validation",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "services": {
            "api": "online",
            "polars": "ready",
            "duckdb": "ready",
            "llm": "ready"
        }
    }

@app.post("/test-upload")
async def test_upload(file: UploadFile = File(...)):
    """Test file upload"""
    print(f"[TEST] Received file: {file.filename}, type: {type(file)}")
    content = await file.read()
    print(f"[TEST] Read {len(content)} bytes")
    return {"filename": file.filename, "size": len(content)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
