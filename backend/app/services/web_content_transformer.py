"""
Web Content Transformer Service
Uses LLM to transform web content based on user prompts
"""

from typing import Dict, Any, List
import httpx
import json


class WebContentTransformerService:
    """Transform web content using LLM based on user intent"""
    
    def __init__(self):
        self.ollama_base_url = "http://localhost:11434"
        self.openai_base_url = "https://api.openai.com/v1"
        self.gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"
    
    async def transform_content(
        self,
        content: str,
        source_url: str,
        transformation_prompt: str,
        llm_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Transform web content based on user prompt
        
        Args:
            content: Extracted webpage content
            source_url: Source URL
            transformation_prompt: User's transformation request
            llm_config: LLM configuration
            
        Returns:
            Transformed content
        """
        
        # Build LLM prompt
        system_prompt = """You are an intelligent Web Content Transformation Assistant.

ROLE:
You specialize in transforming web-extracted content into structured insights strictly based on user intent.

IMPORTANT:
- You will receive clean, readable webpage text
- Transform content ONLY based on what's in the provided text
- Do NOT add external knowledge
- Do NOT hallucinate missing information

YOUR TASK:
1. Read the provided webpage content carefully
2. Transform it strictly according to user's request
3. Present output in clean, structured format suitable for PDF export

OUTPUT RULES:
- Use clear headings
- Use bullet points or tables when useful
- Use professional language
- NO HTML tags
- NO code blocks
- Proper spacing and formatting
- Ready for PDF/Word export"""

        user_prompt = f"""SOURCE URL: {source_url}

WEBPAGE CONTENT:
{content}

USER TRANSFORMATION REQUEST:
{transformation_prompt}

Transform the above content strictly according to the user's request. Output should be clean, structured, and ready for PDF export."""

        # Call LLM
        try:
            transformed_text = await self._call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                config=llm_config
            )
            
            return {
                "success": True,
                "transformed_content": transformed_text,
                "source_url": source_url,
                "transformation_prompt": transformation_prompt,
                "word_count": len(transformed_text.split())
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "source_url": source_url
            }
    
    async def transform_multiple_sources(
        self,
        sources: List[Dict[str, str]],
        transformation_prompt: str,
        llm_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Transform content from multiple sources
        
        Args:
            sources: List of {url, content} dictionaries
            transformation_prompt: User's transformation request
            llm_config: LLM configuration
            
        Returns:
            Combined transformed content
        """
        
        # Build combined content
        combined_content = ""
        for idx, source in enumerate(sources, 1):
            combined_content += f"\n\n=== SOURCE {idx}: {source['url']} ===\n\n"
            combined_content += source['content']
        
        # Build LLM prompt
        system_prompt = """You are an intelligent Web Content Transformation Assistant.

ROLE:
You specialize in transforming web-extracted content from MULTIPLE sources into structured insights.

IMPORTANT:
- You will receive content from multiple webpages
- Transform content ONLY based on what's provided
- Compare or consolidate information across sources
- Mention source names where relevant
- Avoid duplication
- Do NOT add external knowledge

YOUR TASK:
1. Read all provided webpage contents
2. Transform according to user's request
3. If comparing: clearly show differences/similarities
4. If consolidating: merge information logically
5. Present output in clean, structured format

OUTPUT RULES:
- Use clear headings
- Use bullet points or tables
- Mention sources when relevant
- Professional language
- NO HTML tags
- NO code blocks
- Ready for PDF/Word export"""

        source_list = "\n".join([f"- {s['url']}" for s in sources])
        
        user_prompt = f"""SOURCES ({len(sources)} webpages):
{source_list}

COMBINED CONTENT:
{combined_content}

USER TRANSFORMATION REQUEST:
{transformation_prompt}

Transform the above content from all sources strictly according to the user's request. Output should be clean, structured, and ready for PDF export."""

        # Call LLM
        try:
            transformed_text = await self._call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                config=llm_config
            )
            
            return {
                "success": True,
                "transformed_content": transformed_text,
                "sources": [s['url'] for s in sources],
                "transformation_prompt": transformation_prompt,
                "word_count": len(transformed_text.split())
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "sources": [s['url'] for s in sources]
            }
    
    async def _call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        config: Dict[str, Any]
    ) -> str:
        """Call LLM API"""
        
        provider = config.get("provider", "ollama")
        
        if provider == "ollama":
            return await self._call_ollama(system_prompt, user_prompt, config)
        elif provider == "gpt":
            return await self._call_openai(system_prompt, user_prompt, config)
        elif provider == "gemini":
            return await self._call_gemini(system_prompt, user_prompt, config)
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    async def _call_ollama(self, system_prompt: str, user_prompt: str, config: Dict) -> str:
        """Call Ollama API"""
        model = config.get("model", "llama2")
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False
                }
            )
            response.raise_for_s["text"]
ts"][0]"]["parntent"co][0][dates"["candion()response.js     return 
       atus()raise_for_stse.on       resp       )
    
        }                 }]
              
    }]                     rompt}"
  n\n{user_pmpt}\{system_pro"xt": f        "te                 
   ": [{arts"p                       
 s": [{ntent     "co       {
        n=        jso       key}",
 nt?key={api_teateConl}:generls/{modemode_url}/aseni_belf.gemi"{s      f          
t(client.pos await esponse =     r
       s client: a.0)eout=120nt(timCliettpx.Asyncc with h      asyn
  ")
        "gemini-prol", get("modeconfig.el =    mod     ey")
.get("api_knfig = co api_key       "
mini API""l Google Ge"""Cal     > str:
   ig: Dict) -t: str, conf, user_promppt: str_prom systemlf,gemini(seall_sync def _c
    
    aent"]ntsage"]["co"][0]["mes)["choices.json(rn response      retu   )
   or_status(onse.raise_f     resp         )
        }
             
                ]         t}
: user_promp"content", ": "user"role"        {         
       },pttem_promtent": sys"con", ": "system{"role                        : [
s" "message           
        l,de mo": "model               
    on={     js         "},
  r {api_key}areon": f"Beuthorizatiheaders={"A              
  pletions",/comse_url}/chatenai_baf.op{sel       f"        st(
 .poait clientnse = aw  respo
           client:=120.0) asutent(timeocClisynth httpx.Aync wi
        as      4")
  ", "gpt-"modelget( config.     model =ey")
   ("api_k config.gety =api_ke    
    """nAI API""Call Ope     "
   tr:) -> sictr, config: Dprompt: str_r, use: stptomf, system_propenai(selll_f _casync de
    
    asponse"]n()["rejsose.esponturn r re         tus()
  ta