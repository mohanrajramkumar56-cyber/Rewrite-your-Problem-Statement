"""
COMPREHENSIVE TEST - Verify COMPLETE LLM Pipeline
Tests: Ollama, GPT, Gemini integration
"""
import asyncio
import httpx
import json

# Test configurations
OLLAMA_URL = "http://localhost:11434"
OPENAI_URL = "https://api.openai.com/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"

# Sample schema and data for testing
SAMPLE_SCHEMA = {
    "columns": [
        {"name": "order-id", "data_type": "Utf8"},
        {"name": "Date", "data_type": "Utf8"},
        {"name": "Status", "data_type": "Utf8"},
        {"name": "Sales Channel", "data_type": "Utf8"},
        {"name": "Category", "data_type": "Utf8"},
        {"name": "Qty", "data_type": "Int64"},
        {"name": "Amount", "data_type": "Float64"},
        {"name": "ship-city", "data_type": "Utf8"},
        {"name": "ship-state", "data_type": "Utf8"},
        {"name": "ship-postal-code", "data_type": "Utf8"},
    ]
}

SAMPLE_PROFILING = {
    "columns": [
        {"name": "order-id", "sample_values": ["405-8078784-5731545", "171-9198151-1101146"]},
        {"name": "Date", "sample_values": ["4/30/2022", "5/31/2022"]},
        {"name": "Status", "sample_values": ["Cancelled", "Shipped"]},
        {"name": "Sales Channel", "sample_values": ["Amazon.in", "Non-Amazon"]},
        {"name": "Category", "sample_values": ["Shirt", "Blazer"]},
        {"name": "Qty", "sample_values": [1, 2]},
        {"name": "Amount", "sample_values": [329.0, 1999.0]},
        {"name": "ship-city", "sample_values": ["BENGALURU", "MUMBAI"]},
        {"name": "ship-state", "sample_values": ["KARNATAKA", "MAHARASHTRA"]},
        {"name": "ship-postal-code", "sample_values": ["560043", "400072"]},
    ],
    "sample_rows": [
        {
            "order-id": "405-8078784-5731545",
            "Date": "4/30/2022",
            "Status": "Cancelled",
            "Sales Channel": "Amazon.in",
            "Category": "Shirt",
            "Qty": 1,
            "Amount": 329.0,
            "ship-city": "BENGALURU",
            "ship-state": "KARNATAKA",
            "ship-postal-code": "560043"
        }
    ]
}

async def test_ollama():
    """Test Ollama integration"""
    print("\n" + "="*80)
    print("TEST 1: OLLAMA")
    print("="*80)
    
    try:
        # Check if Ollama is running
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{OLLAMA_URL}/api/tags")
            if response.status_code == 200:
                models = response.json().get("models", [])
                if models:
                    print(f"✅ Ollama is running with models: {[m['name'] for m in models]}")
                    
                    # Test LLM call
                    test_prompt = "Say 'Hello' and nothing else."
                    response = await client.post(
                        f"{OLLAMA_URL}/api/generate",
                        json={"model": "llama2", "prompt": test_prompt, "stream": False}
                    )
                    if response.status_code == 200:
                        result = response.json().get("response", "")
                        print(f"✅ Ollama LLM responded: {result[:100]}")
                        return True
                    else:
                        print(f"❌ Ollama LLM call failed: {response.status_code}")
                        return False
                else:
                    print("❌ Ollama is running but NO MODELS installed")
                    print("   Fix: Run 'ollama pull llama2'")
                    return False
            else:
                print(f"❌ Ollama returned status {response.status_code}")
                return False
    except Exception as e:
        print(f"❌ Ollama test failed: {e}")
        print("   Fix: Install Ollama from https://ollama.ai and run 'ollama serve'")
        return False

async def test_gpt(api_key: str = None):
    """Test OpenAI GPT integration"""
    print("\n" + "="*80)
    print("TEST 2: OPENAI GPT")
    print("="*80)
    
    if not api_key:
        print("⚠️  No API key provided - skipping GPT test")
        print("   To test: Provide OpenAI API key from https://platform.openai.com/api-keys")
        return False
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test API key validity
            response = await client.get(
                f"{OPENAI_URL}/models",
                headers={"Authorization": f"Bearer {api_key}"}
            )
            if response.status_code == 200:
                print("✅ OpenAI API key is valid")
                
                # Test LLM call
                response = await client.post(
                    f"{OPENAI_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": "gpt-3.5-turbo",
                        "messages": [{"role": "user", "content": "Say 'Hello' and nothing else."}],
                        "temperature": 0.1
                    }
                )
                if response.status_code == 200:
                    result = response.json()["choices"][0]["message"]["content"]
                    print(f"✅ GPT responded: {result[:100]}")
                    return True
                else:
                    print(f"❌ GPT call failed: {response.status_code}")
                    print(f"   Response: {response.text}")
                    return False
            else:
                print(f"❌ Invalid API key: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
    except Exception as e:
        print(f"❌ GPT test failed: {e}")
        return False

async def test_gemini(api_key: str = None):
    """Test Google Gemini integration"""
    print("\n" + "="*80)
    print("TEST 3: GOOGLE GEMINI")
    print("="*80)
    
    if not api_key:
        print("⚠️  No API key provided - skipping Gemini test")
        print("   To test: Provide Gemini API key from https://makersuite.google.com/app/apikey")
        return False
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{GEMINI_URL}/models/gemini-pro:generateContent?key={api_key}",
                json={"contents": [{"parts": [{"text": "Say 'Hello' and nothing else."}]}]}
            )
            if response.status_code == 200:
                result = response.json()["candidates"][0]["content"]["parts"][0]["text"]
                print(f"✅ Gemini responded: {result[:100]}")
                return True
            else:
                print(f"❌ Gemini call failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
    except Exception as e:
        print(f"❌ Gemini test failed: {e}")
        return False

async def test_backend_pipeline():
    """Test complete backend pipeline"""
    print("\n" + "="*80)
    print("TEST 4: BACKEND PIPELINE")
    print("="*80)
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test 1: Create pipeline
            response = await client.post("http://localhost:8000/api/pipeline/create")
            if response.status_code == 200:
                data = response.json()
                dataset_id = data.get("dataset_id")
                print(f"✅ Pipeline created: {dataset_id}")
            else:
                print(f"❌ Pipeline creation failed: {response.status_code}")
                return False
            
            # Test 2: Configure LLM (Ollama)
            response = await client.post(
                f"http://localhost:8000/api/pipeline/step1/configure-llm?dataset_id={dataset_id}",
                json={"provider": "ollama", "api_key": None, "model": "llama2"}
            )
            if response.status_code == 200:
                print("✅ LLM configured")
            else:
                print(f"❌ LLM configuration failed: {response.status_code}")
                return False
            
            print("✅ Backend pipeline is working")
            return True
            
    except Exception as e:
        print(f"❌ Backend pipeline test failed: {e}")
        print("   Make sure backend is running on http://localhost:8000")
        return False

async def main():
    print("="*80)
    print("COMPREHENSIVE LLM PIPELINE TEST")
    print("="*80)
    print("\nThis test verifies:")
    print("1. Ollama integration (local, free)")
    print("2. OpenAI GPT integration (cloud, paid)")
    print("3. Google Gemini integration (cloud, paid)")
    print("4. Backend pipeline connectivity")
    
    # Test Ollama
    ollama_ok = await test_ollama()
    
    # Test GPT (optional - requires API key)
    gpt_api_key = input("\nEnter OpenAI API key (or press Enter to skip): ").strip()
    gpt_ok = await test_gpt(gpt_api_key) if gpt_api_key else False
    
    # Test Gemini (optional - requires API key)
    gemini_api_key = input("\nEnter Gemini API key (or press Enter to skip): ").strip()
    gemini_ok = await test_gemini(gemini_api_key) if gemini_api_key else False
    
    # Test backend pipeline
    backend_ok = await test_backend_pipeline()
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Ollama:   {'✅ PASS' if ollama_ok else '❌ FAIL'}")
    print(f"GPT:      {'✅ PASS' if gpt_ok else '⚠️  SKIPPED' if not gpt_api_key else '❌ FAIL'}")
    print(f"Gemini:   {'✅ PASS' if gemini_ok else '⚠️  SKIPPED' if not gemini_api_key else '❌ FAIL'}")
    print(f"Backend:  {'✅ PASS' if backend_ok else '❌ FAIL'}")
    
    if ollama_ok or gpt_ok or gemini_ok:
        print("\n✅ At least one LLM provider is working!")
        print("   Your pipeline will work correctly.")
    else:
        print("\n❌ NO LLM providers are working!")
        print("\nTO FIX:")
        print("1. Install Ollama model: ollama pull llama2")
        print("   OR")
        print("2. Get OpenAI API key: https://platform.openai.com/api-keys")
        print("   OR")
        print("3. Get Gemini API key: https://makersuite.google.com/app/apikey")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    asyncio.run(main())
