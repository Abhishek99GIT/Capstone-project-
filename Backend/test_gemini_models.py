"""
Test Gemini with alternative model (gemini-1.5-flash)
This model has a separate quota pool
"""
import os
from dotenv import load_dotenv
import time

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

print("=" * 70)
print("TESTING GEMINI MODELS - QUOTA CHECK")
print("=" * 70)
print()

# Try different models to find one with available quota
models_to_test = [
    "gemini-1.5-flash",
    "gemini-1.5-flash-8b",
    "gemini-2.0-flash-exp",
]

try:
    import google.genai as genai
    client = genai.Client(api_key=api_key)
    
    for model in models_to_test:
        print(f"Testing: {model}")
        try:
            response = client.models.generate_content(
                model=model,
                contents="Say 'Hello' in one word"
            )
            print(f"  ✅ {model} - WORKING!")
            print(f"  Response: {response.text.strip()}")
            print()
            
            # If this model works, suggest using it
            print("=" * 70)
            print(f"✅ SUCCESS! Use this model: {model}")
            print("=" * 70)
            print()
            print(f"Update your .env file:")
            print(f"GEMINI_MODEL={model}")
            print()
            break
            
        except Exception as e:
            if "429" in str(e):
                print(f"  ⚠️  {model} - Quota exceeded")
            elif "404" in str(e):
                print(f"  ⚠️  {model} - Model not available")
            else:
                print(f"  ❌ {model} - Error: {str(e)[:100]}")
            print()
    else:
        print("=" * 70)
        print("❌ ALL MODELS QUOTA EXCEEDED")
        print("=" * 70)
        print()
        print("Options:")
        print("1. Wait 1-2 minutes for quota reset")
        print("2. Switch to OpenAI: LLM_PROVIDER=openai")
        print("3. Check usage: https://ai.dev/rate-limit")
        print()

except Exception as e:
    print(f"❌ Setup error: {e}")
