"""
Test Column Selection Feature
Verifies that selected columns are properly sent to backend and used by LLM
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_column_selection():
    """Test the column selection feature"""
    
    print("=" * 60)
    print("COLUMN SELECTION FEATURE TEST")
    print("=" * 60)
    
    # Step 1: Create pipeline
    print("\n1. Creating pipeline...")
    response = requests.post(f"{BASE_URL}/api/pipeline/create")
    data = response.json()
    dataset_id = data["dataset_id"]
    print(f"   ✅ Pipeline created: {dataset_id}")
    
    # Step 2: Configure LLM (Ollama)
    print("\n2. Configuring LLM...")
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step1/configure-llm?dataset_id={dataset_id}",
        json={"provider": "ollama", "api_key": None, "model": None}
    )
    data = response.json()
    print(f"   ✅ LLM configured: {data.get('message', 'Success')}")
    
    # Step 3: Upload test file
    print("\n3. Uploading test file...")
    with open("backend/test_data.csv", "rb") as f:
        files = {"file": ("test_data.csv", f, "text/csv")}
        response = requests.post(
            f"{BASE_URL}/api/pipeline/step2/upload-csv?dataset_id={dataset_id}",
            files=files
        )
    data = response.json()
    
    if data.get("success"):
        print(f"   ✅ File uploaded successfully")
        print(f"   Total columns: {data['profile']['column_count']}")
        
        # Get all column names
        all_columns = [col["name"] for col in data["schema"]["columns"]]
        print(f"   All columns: {all_columns}")
        
        # Step 4: Test with selected columns
        print("\n4. Testing transformation with SELECTED columns...")
        
        # Select only first 3 columns
        selected_columns = all_columns[:3]
        print(f"   Selected columns: {selected_columns}")
        
        response = requests.post(
            f"{BASE_URL}/api/pipeline/step3/understand",
            json={
                "dataset_id": dataset_id,
                "instructions": "remove all null values",
                "mapping_document": None,
                "selected_columns": selected_columns  # NEW FEATURE
            }
        )
        
        result = response.json()
        
        if result.get("success"):
            print(f"   ✅ Transformation understood!")
            print(f"   Understanding: {json.dumps(result.get('understanding', {}), indent=2)}")
        else:
            print(f"   ❌ Failed: {result.get('detail', 'Unknown error')}")
            
        # Step 5: Test with ALL columns
        print("\n5. Testing transformation with ALL columns...")
        
        response = requests.post(
            f"{BASE_URL}/api/pipeline/step3/understand",
            json={
                "dataset_id": dataset_id,
                "instructions": "remove all null values",
                "mapping_document": None,
                "selected_columns": all_columns  # All columns
            }
        )
        
        result = response.json()
        
        if result.get("success"):
            print(f"   ✅ Transformation understood!")
            print(f"   Understanding: {json.dumps(result.get('understanding', {}), indent=2)}")
        else:
            print(f"   ❌ Failed: {result.get('detail', 'Unknown error')}")
            
    else:
        print(f"   ❌ Upload failed: {data.get('detail', 'Unknown error')}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_column_selection()
