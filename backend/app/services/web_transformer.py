"""
Web Content Transformer - Uses LLM to transform web content
"""

from typing import Dict, Any
import httpx


class WebTransformerService:
    """Transform web content using LLM"""
    
    def __init__(self):
        self.ollama_url = "http://localhost:11434"
    
    async def transform(self, content: str, prompt: str, llm_config: Dict) -> str:
        """Transform web content based on user prompt"""
        
        system = """You transform web content based on user requests.
Rules: Use only provided content, no external info, clean format for PDF export."""
        
        full_prompt = f"{system}\n\nCONTENT:\n{content}\n\nREQUEST: {prompt}"
        
        provider = llm_config.get("provider", "ollama")
        
        if provider == "ollama":
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={"model": "llama2", "prompt": full_prompt, "stream": False}
                )
                return resp.json()["response"]
        
        return "LLM transformation not available"
