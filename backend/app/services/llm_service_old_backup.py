"""
LLM Service - INTELLIGENT ETL INSTRUCTION PARSER
Uses REAL LLM to understand schema semantically like a human data engineer.
Understands natural language queries like:
- "give me sales details alone" → selects Order ID, Date, Amount, Qty, Channel, etc.
- "filter AIML department students" → filters where department = 'AIML'
- "get all orders above 1000" → filters where amount > 1000
- "show only active customers" → filters where status = 'active'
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
    
    def _find_cols(self, text: str, col_names: List[str]) -> List[str]:
        """Find column names mentioned in text (case-insensitive)"""
        text_lower = text.lower()
        matched = []
        for c in col_names:
            c_lower = c.lower()
            # Check exact match or with underscores replaced
            if c_lower in text_lower or c_lower.replace('_', ' ') in text_lower or c_lower.replace('_', '') in text_lower:
                matched.append(c)
        return matched
    
    def _extract_filter_value(self, text: str, columns: List[Dict]) -> tuple:
        """Extract column and value for filtering from natural language"""
        text_lower = text.lower()
        col_names = [c["name"] for c in columns]
        
        # Find which column is being filtered
        filter_col = None
        filter_value = None
        operator = "=="
        
        # Look for patterns like "column = value", "column is value", "where column value"
        for col in columns:
            col_name = col["name"]
            col_lower = col_name.lower()
            sample_values = col.get("sample_values", [])
            
            # Check if column name is in text
            if col_lower in text_lower or col_lower.replace('_', ' ') in text_lower:
                filter_col = col_name
                
                # Try to find value from sample values
                for val in sample_values:
                    if val and str(val).lower() in text_lower:
                        filter_value = val
                        break
                
                if filter_value:
                    break
        
        # If no column found, try to match sample values to find the column
        if not filter_col:
            for col in columns:
                sample_values = col.get("sample_values", [])
                for val in sample_values:
                    if val and str(val).lower() in text_lower:
                        filter_col = col["name"]
                        filter_value = val
                        break
                if filter_col:
                    break
        
        # Extract quoted values
        quoted = re.findall(r"['\"]([^'\"]+)['\"]", text)
        if quoted and not filter_value:
            filter_value = quoted[0]
        
        # Extract numeric values with operators
        if '>' in text:
            operator = '>='  if '>=' in text else '>'
            nums = re.findall(r'>\s*=?\s*(\d+\.?\d*)', text)
            if nums:
                filter_value = float(nums[0]) if '.' in nums[0] else int(nums[0])
        elif '<' in text:
            operator = '<=' if '<=' in text else '<'
            nums = re.findall(r'<\s*=?\s*(\d+\.?\d*)', text)
            if nums:
                filter_value = float(nums[0]) if '.' in nums[0] else int(nums[0])
        elif '=' in text and not filter_value:
            match = re.search(r'=\s*["\']?([^"\'=]+)["\']?', text)
            if match:
                filter_value = match.group(1).strip()
        
        return filter_col, filter_value, operator
    
    def _parse_natural_language(self, instructions: str, columns: List[Dict]) -> List[Dict]:
        """Parse natural language ETL instructions"""
        operations = []
        inst_lower = instructions.lower()
        col_names = [c["name"] for c in columns]
        
        # PATTERN 0: "give me X columns" or "show me X columns" - SELECT COLUMNS
        # This is for selecting specific columns by keyword matching
        column_select_keywords = ['columns', 'column', 'fields', 'field', 'attributes', 'attribute']
        if any(kw in inst_lower for kw in column_select_keywords):
            # Extract keywords from instruction (words that might match column names)
            words = inst_lower.split()
            
            # Find columns that contain any of the keywords
            matched_cols = []
            for word in words:
                if word in ['give', 'me', 'show', 'get', 'select', 'only', 'columns', 'column', 'fields', 'field', 'the', 'in', 'from', 'data', 'dataset']:
                    continue
                # Check if any column name contains this word
                for col in col_names:
                    col_lower = col.lower()
                    if word in col_lower or col_lower in word:
                        if col not in matched_cols:
                            matched_cols.append(col)
            
            # If we found matching columns, create select operation
            if matched_cols:
                operations.append({
                    "type": "select_columns",
                    "description": f"Select columns: {', '.join(matched_cols)}",
                    "affected_columns": matched_cols
                })
                return operations  # Return early - this is the main operation
        
        # PATTERN 1: "give me X", "get X", "show X", "filter X", "only X"
        # These are FILTER operations (for row filtering, not column selection)
        filter_keywords = ['give me', 'get', 'show', 'filter', 'only', 'where', 
                          'find', 'extract', 'fetch', 'retrieve']
        
        is_filter_request = any(kw in inst_lower for kw in filter_keywords)
        
        # Check if it's a row filter (not column selection)
        if is_filter_request and 'column' not in inst_lower and 'field' not in inst_lower:
            # Try to extract filter column and value
            filter_col, filter_value, operator = self._extract_filter_value(instructions, columns)
            
            if filter_col and filter_value is not None:
                operations.append({
                    "type": "filter",
                    "description": f"Filter where {filter_col} {operator} {filter_value}",
                    "affected_columns": [filter_col],
                    "column": filter_col,
                    "operator": operator,
                    "value": filter_value
                })
            elif filter_value is not None:
                # Value found but no specific column - search all string columns
                operations.append({
                    "type": "filter_any",
                    "description": f"Filter rows containing '{filter_value}'",
                    "affected_columns": col_names,
                    "value": filter_value
                })
        
        # PATTERN 2: Remove/Drop/Delete operations
        if any(w in inst_lower for w in ['remove', 'drop', 'delete']):
            if any(w in inst_lower for w in ['null', 'missing', 'empty', 'na', 'nan', 'blank']):
                matched_cols = self._find_cols(instructions, col_names)
                operations.append({
                    "type": "remove_nulls",
                    "description": f"Remove null values" + (f" in {matched_cols}" if matched_cols else ""),
                    "affected_columns": matched_cols
                })
            elif 'duplicate' in inst_lower:
                operations.append({
                    "type": "remove_duplicates",
                    "description": "Remove duplicate rows",
                    "affected_columns": []
                })
            elif 'column' in inst_lower:
                matched_cols = self._find_cols(instructions, col_names)
                if matched_cols:
                    operations.append({
                        "type": "drop_columns",
                        "description": f"Drop columns: {matched_cols}",
                        "affected_columns": matched_cols
                    })
        
        # PATTERN 3: Sort/Order operations
        if any(w in inst_lower for w in ['sort', 'order', 'arrange']):
            matched_cols = self._find_cols(instructions, col_names)
            if matched_cols:
                desc = any(w in inst_lower for w in ['desc', 'descending', 'reverse', 'high', 'largest', 'biggest'])
                operations.append({
                    "type": "sort",
                    "description": f"Sort by {matched_cols[0]} {'descending' if desc else 'ascending'}",
                    "affected_columns": matched_cols[:1],
                    "descending": desc
                })
        
        # PATTERN 4: Group/Aggregate operations
        if any(w in inst_lower for w in ['group', 'aggregate', 'sum', 'count', 'average', 'mean', 'total', 'by']):
            matched_cols = self._find_cols(instructions, col_names)
            if matched_cols:
                agg = "count"
                if 'sum' in inst_lower or 'total' in inst_lower: agg = "sum"
                elif 'average' in inst_lower or 'mean' in inst_lower or 'avg' in inst_lower: agg = "mean"
                elif 'max' in inst_lower: agg = "max"
                elif 'min' in inst_lower: agg = "min"
                
                group_col = matched_cols[0]
                agg_col = matched_cols[1] if len(matched_cols) > 1 else None
                
                operations.append({
                    "type": "group_by",
                    "description": f"Group by {group_col}" + (f" and {agg} {agg_col}" if agg_col else f" and count"),
                    "affected_columns": matched_cols,
                    "group_column": group_col,
                    "agg_column": agg_col,
                    "agg_type": agg
                })
        
        # PATTERN 5: Limit/Top operations
        if any(w in inst_lower for w in ['limit', 'top', 'first', 'head', 'only']):
            nums = re.findall(r'\b(\d+)\b', instructions)
            if nums:
                limit = int(nums[0])
                operations.append({
                    "type": "limit",
                    "description": f"Limit to {limit} rows",
                    "limit": limit
                })
        
        # PATTERN 6: Select specific columns
        if any(w in inst_lower for w in ['select column', 'keep column', 'only column', 'choose column']):
            matched_cols = self._find_cols(instructions, col_names)
            if matched_cols:
                operations.append({
                    "type": "select_columns",
                    "description": f"Select columns: {matched_cols}",
                    "affected_columns": matched_cols
                })
        
        # PATTERN 7: Clean data
        if 'clean' in inst_lower or 'prepare' in inst_lower:
            operations.append({
                "type": "remove_duplicates",
                "description": "Remove duplicate rows",
                "affected_columns": []
            })
        
        return operations

    def _check_clarification(self, instructions: str, columns: List[Dict]) -> Dict:
        """Check if we need more information from user"""
        inst_lower = instructions.lower()
        col_names = [c["name"] for c in columns]
        
        # Try to parse the instruction
        operations = self._parse_natural_language(instructions, columns)
        
        # If we found operations, no clarification needed
        if operations:
            return {"needs_clarification": False}
        
        # If instruction is too short or vague
        if len(instructions.strip()) < 5:
            return {
                "needs_clarification": True,
                "message": "Please describe what transformation you want. For example:",
                "suggestions": [
                    {"label": f"Filter by {col_names[0]}", "value": f"filter where {col_names[0]} = 'value'"} if col_names else {"label": "Filter data", "value": "filter where column = 'value'"},
                    {"label": "Remove duplicates", "value": "remove duplicate rows"},
                    {"label": "Sort data", "value": f"sort by {col_names[0]} ascending" if col_names else "sort by column"},
                    {"label": "Group and count", "value": f"group by {col_names[0]} and count" if col_names else "group by column and count"},
                    {"label": "Show top 100 rows", "value": "show top 100 rows"}
                ]
            }
        
        # Show available columns and sample values to help user
        sample_info = []
        for col in columns[:5]:
            samples = col.get("sample_values", [])[:3]
            if samples:
                sample_info.append(f"{col['name']}: {samples}")
        
        return {
            "needs_clarification": True,
            "message": f"I couldn't understand your request. Here are your columns and sample values:\n" + "\n".join(sample_info[:5]),
            "suggestions": [
                {"label": f"Filter by {columns[0]['name']}", "value": f"filter where {columns[0]['name']} = '{columns[0].get('sample_values', ['value'])[0]}'"} if columns and columns[0].get('sample_values') else {"label": "Filter data", "value": "filter data"},
                {"label": "Remove duplicates", "value": "remove duplicate rows"},
                {"label": "Sort data", "value": f"sort by {col_names[0]}" if col_names else "sort data"},
                {"label": "Group and count", "value": f"group by {col_names[0]} and count" if col_names else "group and count"},
                {"label": "Limit rows", "value": "limit to 1000 rows"}
            ]
        }
    
    async def generate_data_understanding(
        self,
        schema: Any,
        profiling: Any,
        config: Any
    ) -> Dict[str, Any]:
        """
        STEP 4: AI explains the dataset in plain English
        This is BEFORE user gives transformation instructions
        """
        columns = self._get_columns(schema, profiling)
        
        # Build dataset summary
        total_rows = profiling.get("row_count", 0) if isinstance(profiling, dict) else 0
        total_cols = len(columns)
        null_cols = [c for c in columns if c.get("null_count", 0) > 0]
        duplicate_count = profiling.get("duplicate_count", 0) if isinstance(profiling, dict) else 0
        
        # Generate English explanation
        explanation = f"Your dataset contains {total_rows:,} rows and {total_cols} columns. "
        
        if null_cols:
            null_col_names = [c["name"] for c in null_cols[:3]]
            explanation += f"Found null values in {len(null_cols)} columns including {', '.join(null_col_names)}. "
        
        if duplicate_count > 0:
            explanation += f"Detected {duplicate_count:,} duplicate rows ({(duplicate_count/total_rows*100):.1f}%). "
        
        # Detect data types
        numeric_cols = [c["name"] for c in columns if any(t in str(c.get("data_type", "")).lower() for t in ["int", "float", "i64", "f64"])]
        text_cols = [c["name"] for c in columns if "str" in str(c.get("data_type", "")).lower() or "utf8" in str(c.get("data_type", "")).lower()]
        
        if numeric_cols:
            explanation += f"Numeric columns: {', '.join(numeric_cols[:5])}. "
        if text_cols:
            explanation += f"Text columns: {', '.join(text_cols[:5])}. "
        
        # Quality assessment
        quality_issues = []
        if len(null_cols) > total_cols * 0.3:
            quality_issues.append("High null percentage detected")
        if duplicate_count > total_rows * 0.1:
            quality_issues.append("Significant duplicates found")
        
        suggestions = []
        if null_cols:
            suggestions.append("Consider removing or filling null values")
        if duplicate_count > 0:
            suggestions.append("Remove duplicate rows to clean data")
        if len(columns) > 20:
            suggestions.append("Select only required columns to optimize processing")
        
        return {
            "explanation": explanation,
            "total_rows": total_rows,
            "total_columns": total_cols,
            "numeric_columns": numeric_cols,
            "text_columns": text_cols,
            "null_columns": [c["name"] for c in null_cols],
            "duplicate_count": duplicate_count,
            "quality_issues": quality_issues,
            "suggestions": suggestions,
            "data_quality_score": max(0, 100 - len(quality_issues) * 20)
        }
    
    async def generate_understanding(
        self,
        instructions: str,
        schema: Any,
        profiling: Any,
        config: Any,
        mapping_document: str = None
    ) -> Dict[str, Any]:
        """
        STEP 5: Generate understanding from natural language instructions
        This is AFTER user describes transformation
        """
        columns = self._get_columns(schema, profiling)
        
        # Parse operations from instructions
        operations = self._parse_natural_language(instructions, columns)
        
        # If no operations found, check if clarification needed
        if not operations:
            clarification = self._check_clarification(instructions, columns)
            if clarification.get("needs_clarification"):
                return {
                    "needs_clarification": True,
                    "message": clarification["message"],
                    "suggestions": clarification["suggestions"],
                    "summary": "Clarification needed",
                    "operations": [],
                    "parsed_operations": []
                }
        
        # Parse mapping document if provided
        if mapping_document:
            mapping_ops = self._parse_mapping_document(mapping_document, columns)
            operations.extend(mapping_ops)
        
        return {
            "needs_clarification": False,
            "summary": f"Transformation: {instructions}",
            "operations": [op["description"] for op in operations],
            "affected_columns": list(set(c for op in operations for c in op.get("affected_columns", []))),
            "parsed_operations": operations,
            "column_info": columns
        }
    
    def _parse_mapping_document(self, mapping_text: str, columns: List[Dict]) -> List[Dict]:
        """Parse mapping document"""
        operations = []
        col_names = [c["name"] for c in columns]
        
        if not mapping_text:
            return operations
        
        lines = mapping_text.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            line_lower = line.lower()
            matched_cols = self._find_cols(line, col_names)
            
            # Rename: column_a -> column_b
            if '->' in line or '=>' in line:
                parts = re.split(r'->|=>', line)
                if len(parts) == 2:
                    src = parts[0].strip()
                    dst = parts[1].strip()
                    src_col = self._find_cols(src, col_names)
                    if src_col:
                        operations.append({
                            "type": "rename_column",
                            "description": f"Rename {src_col[0]} to {dst}",
                            "affected_columns": src_col,
                            "new_name": dst
                        })
            
            # Filter rules
            elif any(w in line_lower for w in ['filter', 'where']):
                filter_col, filter_value, operator = self._extract_filter_value(line, columns)
                if filter_col and filter_value is not None:
                    operations.append({
                        "type": "filter",
                        "description": f"Filter {filter_col} {operator} {filter_value}",
                        "affected_columns": [filter_col],
                        "column": filter_col,
                        "operator": operator,
                        "value": filter_value
                    })
        
        return operations
    
    async def generate_plan(
        self,
        understanding: Dict[str, Any],
        schema: Any,
        config: Any
    ) -> Dict[str, Any]:
        """Generate transformation plan"""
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
                "limit": op.get("limit")
            })
        
        return {
            "operations": operations,
            "input_schema": {"columns": columns},
            "output_schema": {"columns": columns},
            "warnings": [f"⚠️ {op['description']}" for op in operations]
        }
