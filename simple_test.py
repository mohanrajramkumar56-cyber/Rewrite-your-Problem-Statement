import requests
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = "http://localhost:8000"

# Create pipeline
response = requests.post(f"{BASE_URL}/api/pipeline/create")
data = response.json()
dataset_id = data['dataset_id']
print(f"Created: {dataset_id}")

# Configure LLM
llm_config = {"provider": "ollama", "model": "llama2"}
response = requests.post(
    f"{BASE_URL}/api/pipeline/step1/configure-llm",
    params={"dataset_id": dataset_id},
    json=llm_config
)
print(f"LLM configured: {response.status_code}")

# Upload CSV
print("Uploading CSV...")
with open("backend/test_data.csv", "rb") as f:
    files = {"file": ("test_data.csv", f, "text/csv")}
    response = requests.post(
        f"{BASE_URL}/api/pipeline/step2/upload-csv",
        params={"dataset_id": dataset_id},
        files=files
    )

print(f"Upload status: {response.status_code}")
print(f"Response: {response.text}")
