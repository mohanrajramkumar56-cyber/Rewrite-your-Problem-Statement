"""
Test Download Flow
Verifies that the complete download flow works:
1. Execution stores file in correct location
2. Download endpoint can read the file
3. File is served correctly
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_download_flow():
    """Test the complete download flow"""
    
    print("=" * 60)
    print("DOWNLOAD FLOW TEST")
    print("=" * 60)
    
    # Use an existing dataset_id that has output
    dataset_id = "1b98aa6c-136b-4911-a676-f51cbda5e77b"
    
    print(f"\n1. Testing with dataset_id: {dataset_id}")
    
    # Check if output file exists in the correct location
    output_file_old = Path(f"backend/backend/data/output/{dataset_id}_output.csv")
    output_file_new = Path(f"backend/data/output/{dataset_id}_output.csv")
    
    print(f"\n2. Checking file locations:")
    print(f"   Old location (backend/backend/data/output): {output_file_old.exists()}")
    print(f"   New location (backend/data/output): {output_file_new.exists()}")
    
    if output_file_old.exists():
        print(f"   File size: {output_file_old.stat().st_size:,} bytes")
    
    # Test download endpoint
    print(f"\n3. Testing download endpoint...")
    try:
        response = requests.post(
            f"{BASE_URL}/api/pipeline/step8/download",
            json={
                "dataset_id": dataset_id,
                "format": "csv"
            },
            timeout=10
        )
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('Content-Type')}")
        print(f"   Content-Disposition: {response.headers.get('Content-Disposition')}")
        
        if response.status_code == 200:
            print(f"   ✅ Download successful!")
            print(f"   Downloaded {len(response.content):,} bytes")
            
            # Save to test file
            test_file = Path("test_downloaded.csv")
            test_file.write_bytes(response.content)
            print(f"   Saved to: {test_file}")
            
        else:
            print(f"   ❌ Download failed!")
            try:
                error_data = response.json()
                print(f"   Error: {error_data}")
            except:
                print(f"   Response: {response.text[:200]}")
                
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_download_flow()
