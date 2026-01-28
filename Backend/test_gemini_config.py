"""
Test Gemini API configuration
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Test using the cURL-style API (REST API)
import requests

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

print("=" * 60)
print("Testing Gemini API Configuration")
print("=" * 60)
print(f"API Key: {api_key[:20]}..." if api_key else "NOT SET")
print(f"Model: {model}")
print()

# Test 1: REST API (like your cURL example)
print("Test 1: REST API (cURL-style)")
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
headers = {
    "Content-Type": "application/json",
    "X-goog-api-key": api_key
}
data = {
    "contents": [
        {
            "parts": [
                {
                    "text": "Say 'Hello from REST API' in 5 words or less"
                }
            ]
        }
    ]
}

try:
    response = requests.post(url, json=data, headers=headers, timeout=10)
    if response.status_code == 200:
        result = response.json()
        text = result["candidates"][0]["content"]["parts"][0]["text"]
        print(f"✅ REST API works: {text.strip()}")
    else:
        print(f"❌ REST API failed: {response.status_code} - {response.text}")
except Exception as e:
    print(f"❌ REST API error: {e}")

print()

# Test 2: Python SDK (google.genai)
print("Test 2: Python SDK (google.genai)")
try:
    import google.genai as genai
    
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents="Say 'Hello from Python SDK' in 5 words or less"
    )
    print(f"✅ Python SDK works: {response.text.strip()}")
except Exception as e:
    print(f"❌ Python SDK error: {e}")

print()
print("=" * 60)
print("Configuration Check Complete")
print("=" * 60)
