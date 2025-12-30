import requests

with open("backend/test_data.csv", "rb") as f:
    files = {"file": ("test.csv", f, "text/csv")}
    response = requests.post("http://localhost:8000/test-upload", files=files)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
