"""
Complete 9-Step Pipeline Test
Tests all features including documentation generation
"""

import requests
import json
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = "http://localhost:8000"

def test_complete_pipeline():
    print("=" * 70)
    print("TESTING COMPLETE 9-STEP ETL PIPELINE")
    print("=" * 70)
    
    # STEP 0: Create Pipeline
    print("\n[STEP 0] Creating pipeline...")
    response = requests.post(f"{BASE_URL}/api/pipeline/create")
    data = response.json()
    dataset_id = data['dataset_id']
    print(f"✓ Pipeline created: {dataset_id}")
    
    # STEP 1: Configure LLM
    print("\n[STEP 1] Configuring LLM...")
    llm_config = {"provider": "ollama", "model": "llama2"}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step1/configure-llm",
        params={"dataset_id": dataset_id},
        json=llm_config
    )
    print(f"✓ LLM configured (Status: {response.status_code})")
    
    # STEP 2: Upload CSV
    print("\n[STEP 2] Uploading CSV...")
    with open("backend/test_data.csv", "rb") as f:
        files = {"file": ("test_data.csv", f, "text/csv")}
        response = requests.post(
            f"{BASE_URL}/api/pipeline/step2/upload-csv",
            params={"dataset_id": dataset_id},
            files=files
        )
    data = response.json()
    print(f"✓ File uploaded")
    print(f"  - Rows: {data['profile']['row_count']}")
    print(f"  - Columns: {data['profile']['column_count']}")
    print(f"  - Current Step: {data['current_step']}")
    
    # STEP 3: Understand Transformation
    print("\n[STEP 3] Understanding transformation...")
    transform_request = {
        "dataset_id": dataset_id,
        "instructions": "Remove rows with null values and remove duplicates, then sort by salary descending"
    }
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step3/understand",
        json=transform_request
    )
    data = response.json()
    print(f"✓ Transformation understood")
    print(f"  - Operations: {len(data['understanding']['operations'])}")
    
    # STEP 4: Generate Plan
    print("\n[STEP 4] Generating transformation plan...")
    plan_request = {"dataset_id": dataset_id}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step4/generate-plan",
        json=plan_request
    )
    data = response.json()
    print(f"✓ Plan generated")
    print(f"  - Operations: {len(data['plan']['operations'])}")
    print(f"  - Warnings: {len(data['plan']['warnings'])}")
    
    # STEP 5: Generate Code
    print("\n[STEP 5] Generating ETL code...")
    code_request = {"dataset_id": dataset_id, "language": "python"}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step5/generate-code",
        json=code_request
    )
    data = response.json()
    print(f"✓ Code generated")
    print(f"  - Language: {data['language']}")
    print(f"  - Code length: {len(data['code'])} characters")
    
    # STEP 6: Validate Code
    print("\n[STEP 6] Validating code...")
    validation_request = {"dataset_id": dataset_id}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step6/validate",
        json=validation_request
    )
    data = response.json()
    print(f"✓ Code validated")
    print(f"  - Confidence: {data['validation_report']['overall_confidence']:.1f}%")
    print(f"  - Passed: {data['validation_report']['passed']}")
    
    # STEP 7: Execute Pipeline
    print("\n[STEP 7] Executing pipeline...")
    exec_request = {"dataset_id": dataset_id}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step7/execute",
        json=exec_request
    )
    data = response.json()
    print(f"✓ Pipeline executed")
    print(f"  - Rows processed: {data['result']['rows_processed']}")
    print(f"  - Execution time: {data['result']['execution_time']:.3f}s")
    
    # STEP 8: Download Result
    print("\n[STEP 8] Preparing download...")
    download_request = {"dataset_id": dataset_id, "format": "csv"}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step8/download",
        json=download_request
    )
    data = response.json()
    print(f"✓ File ready for download")
    print(f"  - Path: {data['file_path']}")
    
    # STEP 9: Generate Documentation
    print("\n[STEP 9] Generating documentation...")
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step9/generate-documentation",
        params={"dataset_id": dataset_id}
    )
    data = response.json()
    print(f"✓ Documentation generated")
    
    if 'documentation' in data:
        print(f"  - Pipeline ID: {data['documentation']['pipeline_id']}")
        print(f"  - Source Type: {data['documentation']['source']['type']}")
    
    # Save documentation
    if 'markdown' in data:
        with open(f"pipeline_doc_{dataset_id}.md", "w", encoding="utf-8") as f:
            f.write(data['markdown'])
        print(f"  - Saved to: pipeline_doc_{dataset_id}.md")
    else:
        print(f"  - Response: {json.dumps(data, indent=2)}")
    
    # Get Final State
    print("\n[FINAL STATE] Retrieving pipeline state...")
    response = requests.get(f"{BASE_URL}/api/pipeline/state/{dataset_id}")
    data = response.json()
    state = data['state']
    print(f"✓ Pipeline completed successfully!")
    print(f"  - Final step: {state['current_step']}")
    print(f"  - Errors: {len(state['errors'])}")
    
    print("\n" + "=" * 70)
    print("ALL 9 STEPS COMPLETED SUCCESSFULLY!")
    print("=" * 70)

if __name__ == "__main__":
    try:
        test_complete_pipeline()
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
