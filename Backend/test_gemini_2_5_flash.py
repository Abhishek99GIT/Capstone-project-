"""
Test Gemini 2.5 Flash model
"""
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = "gemini-2.5-flash"

print("=" * 70)
print("TESTING GEMINI 2.5 FLASH")
print("=" * 70)
print(f"Model: {model}")
print(f"API Key: {api_key[:20]}...{api_key[-4:]}" if api_key else "NOT SET")
print()

try:
    import google.genai as genai
    
    print("Initializing Gemini client...")
    client = genai.Client(api_key=api_key)
    
    print(f"Testing {model}...")
    response = client.models.generate_content(
        model=model,
        contents="Write a haiku about coding in exactly 3 lines."
    )
    
    print()
    print("=" * 70)
    print(f"✅ SUCCESS! {model} is working!")
    print("=" * 70)
    print()
    print("Response:")
    print("-" * 70)
    print(response.text)
    print("-" * 70)
    print()
    
    # Test token counting
    print("Testing token counting...")
    token_response = client.models.count_tokens(
        model=model,
        contents="This is a test message for token counting."
    )
    print(f"✅ Token counting works! Tokens: {token_response.total_tokens}")
    print()
    
    print("=" * 70)
    print(f"RECOMMENDATION: Update your .env to use {model}")
    print("=" * 70)
    print(f"GEMINI_MODEL={model}")
    print()
    
except Exception as e:
    error_str = str(e)
    print()
    print("=" * 70)
    print(f"❌ {model} - ERROR")
    print("=" * 70)
    print(f"Error: {type(e).__name__}")
    print()
    
    if "429" in error_str or "quota" in error_str.lower():
        print("⚠️  QUOTA EXCEEDED")
        print("Wait a few minutes and try again")
        print("Monitor: https://ai.dev/rate-limit")
    elif "404" in error_str or "not found" in error_str.lower():
        print("⚠️  MODEL NOT AVAILABLE")
        print(f"The model '{model}' doesn't exist or isn't available in your region")
        print()
        print("Available models:")
        print("- gemini-2.0-flash (recommended)")
        print("- gemini-2.0-flash-exp")
        print("- gemini-1.5-flash")
        print("- gemini-1.5-pro")
    elif "401" in error_str or "unauthorized" in error_str.lower():
        print("⚠️  AUTHENTICATION ERROR")
        print("Check your API key")
    else:
        print("⚠️  UNEXPECTED ERROR")
        print(f"Details: {error_str[:200]}")
    
    print("=" * 70)
