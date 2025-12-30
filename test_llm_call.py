"""
Test script to verify LLM is being called correctly
"""
import asyncio
import httpx

async def test_ollama():
    """Test if Ollama is running"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get("http://localhost:11434/api/tags")
            if response.status_code == 200:
                print("✅ Ollama is running!")
                print(f"Available models: {response.json()}")
                return True
            else:
                print(f"❌ Ollama returned status {response.status_code}")
                return False
    except Exception as e:
        print(f"❌ Ollama is NOT running: {e}")
        print("\n⚠️  CRITICAL: You need to start Ollama!")
        print("Run: ollama serve")
        return False

async def test_llm_call():
    """Test calling Ollama with a simple prompt"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "llama2",
                    "prompt": "Say 'Hello World' and nothing else.",
                    "stream": False
                }
            )
            if response.status_code == 200:
                result = response.json().get("response", "")
                print(f"✅ LLM responded: {result}")
                return True
            else:
                print(f"❌ LLM call failed with status {response.status_code}")
                return False
    except Exception as e:
        print(f"❌ LLM call failed: {e}")
        return False

async def main():
    print("=" * 80)
    print("TESTING LLM INTEGRATION")
    print("=" * 80)
    
    print("\n1. Testing if Ollama is running...")
    ollama_running = await test_ollama()
    
    if ollama_running:
        print("\n2. Testing LLM call...")
        await test_llm_call()
    else:
        print("\n❌ Cannot test LLM call because Ollama is not running")
        print("\nTO FIX:")
        print("1. Install Ollama from https://ollama.ai")
        print("2. Run: ollama serve")
        print("3. Run: ollama pull llama2")
        print("4. Try again")

if __name__ == "__main__":
    asyncio.run(main())
