
import os
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load env variables
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
print(f"API Key found: {'Yes' if api_key else 'No'}")
if api_key:
    print(f"API Key start: {api_key[:5]}...")

async def check_openai():
    client = AsyncOpenAI(api_key=api_key)
    try:
        print("\nSending test request to OpenAI...")
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=5
        )
        print("✅ Success! Response:")
        print(response.choices[0].message.content)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        if "insufficient_quota" in str(e):
            print("\n🚨 DIAGNOSIS: The API key is valid, but the account has no credits/quota.")
            print("Action: Check platform.openai.com/account/billing")

if __name__ == "__main__":
    asyncio.run(check_openai())
