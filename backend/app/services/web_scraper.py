"""Web Scraper Service"""
import httpx
from bs4 import BeautifulSoup
from typing import Dict, Any
import re


class WebScraperService:
    def __init__(self):
        self.timeout = 30
        self.headers = {'User-Agent': 'Mozilla/5.0'}
    
    async def scrape_url(self, url: str) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, headers=self.headers, follow_redirects=True)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                title = soup.find('title')
                title_text = title.get_text().strip() if title else "Untitled"
                
                for element in soup(['script', 'style', 'nav', 'footer', 'header']):
                    element.decompose()
                
                text = soup.get_text(separator='\n', strip=True)
                text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
                text = re.sub(r' +', ' ', text)
                
                return {
                    "success": True,
                    "url": url,
                    "title": title_text,
                    "content": text.strip(),
                    "word_count": len(text.split()),
                    "char_count": len(text)
                }
        except Exception as e:
            return {"success": False, "error": str(e), "url": url}
