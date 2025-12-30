"""
LLM Service - REAL AI-POWERED ETL INSTRUCTION PARSER
Uses actual LLM to understand schema semantically like a Senior Data Engineer.

CRITICAL: This service MUST use the LLM to understand transformations, not just pattern matching.
"""

from typing import Dict, Any, Optional, List
import httpx
import re
import json


class LLMService:
    """Service for understanding natural language ETL instructions using REAL LLM"""
    
    def __init__(self):
        self.ollama_base_url = "http://localhost:11434"
        self.openai_base_url = "https://api.openai.com/v1"
        self.gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"
    
    async def validate_api_key(self, config: Any) -> bool:
        try:
            provider = config.provider if hasattr(config, 'provider') else config.get('provider')
            if provider == "ollama":
                return True
            elif provider == "gpt":
                api_key = config.api_key if hasattr(config, 'api_key') else config.get('api_key')
                if not api_key:
                    return False
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.openai_base_url}/models",
                        headers={"Authorization": f"Bearer {api_key}"},
                        timeout=10.0
                    )
                    return response.status_code == 200
            return True
        except:
            return True
    
    def _get_columns(self, schema: Any, profiling: Any) -> List[Dict[str, Any]]:
        """Extract column info from schema and profiling"""
        columns = []
        try:
            schema_cols = schema.get('columns', []) if isinstance(schema, dict) else []
            profile_cols = profiling.get('columns', []) if isinstance(profiling, dict) else []
            
            for idx, col in enumerate(schema_cols):
                col_name = col.get('name', f'col{idx}') if isinstance(col, dict) else str(col)
                col_type = col.get('data_type', 'string') if isinstance(col, dict) else 'string'
                
                col_info = {
                    "name": col_name, 
                    "data_type": str(col_type), 
                    "null_count": 0,
                    "sample_values": []
                }
                
                if idx < len(profile_cols):
                    pc = profile_cols[idx]
                    if isinstance(pc, dict):
                        col_info["null_count"] = pc.get('null_count', 0)
                        col_info["sample_values"] = pc.get('sample_values', [])[:5]
                
                columns.append(col_info)
        except Exception as e:
            print(f"[ERROR] Column extraction: {e}")
        return columns
    
    async def _call_llm(self, prompt: str, config: Any) -> str:
        """Call the configured LLM with a prompt"""
        provider = config.provider if hasattr(config, 'provider') else config.get('provider')
        
        try:
            if provider == "ollama":
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        f"{self.ollama_base_url}/api/generate",
                        json={
                            "model": config.model or "llama2",
                            "prompt": prompt,
                            "stream": False
                        }
                    )
                    if response.status_code == 200:
                        return response.json().get("response", "")
            
            elif provider == "gpt":
                api_key = config.api_key if hasattr(config, 'api_key') else config.get('api_key')
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        f"{self.openai_base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {api_key}"},
                        json={
                            "model": config.model or "gpt-4",
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": 0.1
                        }
                    )
                    if response.status_code == 200:
                        return response.json()["choices"][0]["message"]["content"]
            
            elif provider == "gemini":
                api_key = config.api_key if hasattr(config, 'api_key') else config.get('api_key')
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        f"{self.gemini_base_url}/models/gemini-pro:generateContent?key={api_key}",
                        json={"contents": [{"parts": [{"text": prompt}]}]}
                    )
                    if response.status_code == 200:
                        return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        
        except Exception as e:
            print(f"[ERROR] LLM call failed: {e}")
            return ""
        
        return ""
    
    async def generate_understanding(
        self,
        instructions: str,
        schema: Any,
        profiling: Any,
        config: Any,
        mapping_document: str = None
    ) -> Dict[str, Any]:
        """
        CRITICAL METHOD: Use REAL LLM to understand transformation semantically
        
        This method MUST:
        1. Send schema + samples to LLM
        2. Let LLM understand what columns are relevant
        3. Return operations that ACTUALLY transform data
        """
        columns = self._get_columns(schema, profiling)
        
        # Build schema context for LLM
        schema_text = "DATASET SCHEMA:\n"
        for col in columns[:25]:  # Show up to 25 columns
            samples = col.get("sample_values", [])[:3]
            schema_text += f"- Column: {col['name']}\n"
            schema_text += f"  Type: {col['data_type']}\n"
            if samples:
                schema_text += f"  Sample Values: {samples}\n"
            schema_text += "\n"
        
        # Create LLM prompt for semantic understanding
        llm_prompt = f"""You are a Senior Data Engineer analyzing an ETL transformation request.

{schema_text}

USER TRANSFORMATION REQUEST: "{instructions}"

Your task: Analyze the schema and determine EXACTLY which columns the user wants.

CRITICAL RULES:
1. If user says "give me X details" or "show me X alone" → SELECT only columns semantically related to X
2. Think like a human data engineer: 
   - "sales details" = Order ID, Date, Amount, Quantity, Sales Channel, Currency, Category
   - "sales details" ≠ Shipping Address, Fulfillment Status, Internal Flags, Courier Details
3. If user says "filter where" → FILTER rows based on condition
4. If user says "remove nulls" → REMOVE rows with nulls
5. Be STRICT: Only include columns directly related to the user's request

Respond with ONLY valid JSON (no markdown, no explanation):
{{
  "operation_type": "select_columns",
  "reasoning": "Brief explanation of why these columns were chosen",
  "columns_to_select": ["exact_column_name_1", "exact_column_name_2", ...],
  "description": "Human-readable description of what will happen"
}}

JSON:"""
        
        print(f"\n[LLM] Calling {config.provider} with prompt...")
        
        # Call LLM
        llm_response = await self._call_llm(llm_prompt, config)
        
        print(f"[LLM] Response received: {llm_response[:200]}...")
        
        # Parse LLM response
        operations = []
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_text = llm_response
            if "```json" in llm_response:
                json_text = re.search(r'```json\s*(\{.*?\})\s*```', llm_response, re.DOTALL)
                if json_text:
                    json_text = json_text.group(1)
            elif "```" in llm_response:
                json_text = re.search(r'```\s*(\{.*?\})\s*```', llm_response, re.DOTALL)
                if json_text:
                    json_text = json_text.group(1)
            else:
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                if json_match:
                    json_text = json_match.group()
            
            llm_data = json.loads(json_text)
            
            print(f"[LLM] Parsed JSON: {llm_data}")
            
            # Convert LLM response to operations
            op_type = llm_data.get("operation_type", "")
            
            if op_type == "select_columns":
                cols = llm_data.get("columns_to_select", [])
                col_names = [c["name"] for c in columns]
                
                # Validate columns exist (case-insensitive matching)
                valid_cols = []
                for requested_col in cols:
                    # Try exact match first
                    if requested_col in col_names:
                        valid_cols.append(requested_col)
                    else:
                        # Try case-insensitive match
                        for actual_col in col_names:
                            if actual_col.lower() == requested_col.lower():
                                valid_cols.append(actual_col)
                                break
                
                if valid_cols:
                    operations.append({
                        "type": "select_columns",
                        "description": llm_data.get("description", f"Select {len(valid_cols)} relevant columns"),
                        "affected_columns": valid_cols,
                        "reasoning": llm_data.get("reasoning", "LLM-selected columns")
                    })
                    print(f"[LLM] Selected {len(valid_cols)} columns: {valid_cols}")
                else:
                    print(f"[LLM] WARNING: No valid columns found from LLM response")
            
            elif op_type == "filter":
                filter_col = llm_data.get("filter_column")
                filter_val = llm_data.get("filter_value")
                filter_op = llm_data.get("filter_operator", "==")
                if filter_col and filter_val:
                    operations.append({
                        "type": "filter",
                        "description": llm_data.get("description", f"Filter {filter_col}"),
                        "affected_columns": [filter_col],
                        "column": filter_col,
                        "operator": filter_op,
                        "value": filter_val,
                        "reasoning": llm_data.get("reasoning", "")
                    })
        
        except Exception as e:
            print(f"[ERROR] LLM parsing failed: {e}")
            print(f"[ERROR] LLM response was: {llm_response}")
            # Fallback to simple pattern matching
            operations = self._fallback_parse(instructions, columns)
        
        # If no operations found, check if clarification needed
        if not operations:
            return {
                "needs_clarification": True,
                "message": "I couldn't understand your transformation request. Please be more specific.",
                "suggestions": [
                    {"label": "Select specific columns", "value": "give me order id, date, amount columns"},
                    {"label": "Filter data", "value": "filter where status = 'active'"},
                    {"label": "Remove nulls", "value": "remove all null values"},
                    {"label": "Remove duplicates", "value": "remove duplicate rows"}
                ],
                "summary": "Clarification needed",
                "operations": [],
                "parsed_operations": []
            }
        
        return {
            "needs_clarification": False,
            "summary": f"Transformation: {instructions}",
            "operations": [op["description"] for op in operations],
            "affected_columns": list(set(c for op in operations for c in op.get("affected_columns", []))),
            "parsed_operations": operations,
            "column_info": columns,
            "llm_reasoning": operations[0].get("reasoning", "") if operations else ""
        }
    
    def _fallback_parse(self, instructions: str, columns: List[Dict]) -> List[Dict]:
        """Fallback pattern matching if LLM fails"""
        operations = []
        inst_lower = instructions.lower()
        col_names = [c["name"] for c in columns]
        
        # Simple keyword matching for column selection
        if any(kw in inst_lower for kw in ['give me', 'show me', 'select', 'get']):
            # Extract keywords from instruction
            words = inst_lower.split()
            matched_cols = []
            
            for word in words:
                if word in ['give', 'me', 'show', 'get', 'select', 'the', 'in', 'from', 'data', 'dataset', 'alone', 'only']:
                    continue
                # Check if any column name contains this word
                for col in col_names:
                    col_lower = col.lower()
                    if word in col_lower or col_lower in word:
                        if col not in matched_cols:
                            matched_cols.append(col)
            
            if matched_cols:
                operations.append({
                    "type": "select_columns",
                    "description": f"Select columns: {', '.join(matched_cols)}",
                    "affected_columns": matched_cols,
                    "reasoning": "Pattern matching fallback"
                })
        
        return operations
    
    async def generate_plan(
        self,
        understanding: Dict[str, Any],
        schema: Any,
        config: Any
    ) -> Dict[str, Any]:
        """Generate transformation plan from understanding"""
        columns = []
        try:
            if isinstance(schema, dict) and 'columns' in schema:
                columns = schema['columns']
        except:
            pass
        
        parsed_ops = understanding.get("parsed_operations", [])
        
        operations = []
        for op in parsed_ops:
            operations.append({
                "type": op.get("type", "transform"),
                "description": op.get("description", "Transform"),
                "affected_columns": op.get("affected_columns", []),
                "column": op.get("column"),
                "operator": op.get("operator"),
                "value": op.get("value"),
                "descending": op.get("descending", False),
                "agg_type": op.get("agg_type"),
                "group_column": op.get("group_column"),
                "agg_column": op.get("agg_column"),
                "new_name": op.get("new_name"),
                "limit": op.get("limit"),
                "reasoning": op.get("reasoning", "")
            })
        
        return {
            "operations": operations,
            "input_schema": {"columns": columns},
            "output_schema": {"columns": columns},
            "warnings": [f"⚠️ {op['description']}" for op in operations],
            "llm_reasoning": understanding.get("llm_reasoning", "")
        }
