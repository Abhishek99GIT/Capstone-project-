"""
Simple standalone test for Gemini 2.0 Flash
Tests the API directly without any application dependencies
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = "gemini-2.0-flash"

print("=" * 70)
print("GEMINI 2.0 FLASH - STANDALONE TEST")
print("=" * 70)
print(f"Model: {model}")
print(f"API Key: {api_key[:20]}...{api_key[-4:]}" if api_key else "NOT SET")
print()

# Test using google.genai (new SDK)
try:
    import google.genai as genai
    
    print("Initializing Gemini client...")
    client = genai.Client(api_key=api_key)
    
    print("Sending test request...")
    response = client.models.generate_content(
        model=model,
        contents="Write a haiku about artificial intelligence in exactly 3 lines."
    )
    
    print()
    print("✅ SUCCESS! Gemini 2.0 Flash is working!")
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
    print("ALL TESTS PASSED! ✅")
    print("=" * 70)
    
except Exception as e:
    print()
    print("❌ ERROR!")
    print("-" * 70)
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {str(e)}")
    print("-" * 70)
    
    # Check if it's a quota error
    if "429" in str(e) or "quota" in str(e).lower():
        print()
        print("⚠️  QUOTA EXCEEDED - Wait a few minutes and try again")
        print("Monitor your usage: https://ai.dev/rate-limit")
    elif "401" in str(e) or "unauthorized" in str(e).lower():
        print()
        print("⚠️  AUTHENTICATION ERROR - Check your API key")
    else:
        print()
        print("⚠️  UNEXPECTED ERROR - Check the error message above")
    
    print("=" * 70)
