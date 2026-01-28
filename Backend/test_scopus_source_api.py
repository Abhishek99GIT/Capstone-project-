"""
Test Scopus Source API access for journal quartile/CiteScore data
"""

import asyncio
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

SCOPUS_API_KEY = os.getenv("SCOPUS_API_KEY")
SCOPUS_INST_TOKEN = os.getenv("SCOPUS_INST_TOKEN")

# Test with a known journal (Nature - ISSN: 0028-0836)
TEST_ISSN = "0028-0836"

async def test_source_api():
    """Test if we can access Scopus Source API for quartile data"""
    
    headers = {
        "X-ELS-APIKey": SCOPUS_API_KEY,
        "Accept": "application/json"
    }
    if SCOPUS_INST_TOKEN:
        headers["X-ELS-Insttoken"] = SCOPUS_INST_TOKEN
    
    # Scopus Source API endpoints to try
    endpoints_to_test = [
        # Serial Title API (journal metadata)
        f"https://api.elsevier.com/content/serial/title/issn/{TEST_ISSN}",
        
        # Source API (alternative endpoint)
        f"https://api.elsevier.com/content/source/issn/{TEST_ISSN}",
        
        # Search for source
        f"https://api.elsevier.com/content/search/index:SCOPUS?query=ISSN({TEST_ISSN})",
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for idx, url in enumerate(endpoints_to_test, 1):
            print(f"\n{'='*70}")
            print(f"Test {idx}: {url}")
            print('='*70)
            
            try:
                response = await client.get(url, headers=headers)
                print(f"Status Code: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"[SUCCESS] Response keys: {list(data.keys())}")
                    
                    # Try to find quartile/CiteScore data
                    import json
                    print(f"\nFull Response (first 1000 chars):")
                    print(json.dumps(data, indent=2)[:1000])
                    
                    # Check for CiteScore or quartile fields
                    json_str = json.dumps(data).lower()
                    if 'citescore' in json_str:
                        print("\n[FOUND] CiteScore data!")
                    if 'quartile' in json_str or 'sjr' in json_str:
                        print("[FOUND] Quartile/SJR data!")
                        
                elif response.status_code == 401:
                    print("[ERROR] 401 Unauthorized - API key invalid or insufficient permissions")
                elif response.status_code == 403:
                    print("[ERROR] 403 Forbidden - No access to this endpoint (subscription required)")
                elif response.status_code == 404:
                    print("[WARNING] 404 Not Found - Endpoint or resource doesn't exist")
                else:
                    print(f"[WARNING] Unexpected status: {response.status_code}")
                    print(f"Response: {response.text[:200]}")
                    
            except Exception as e:
                print(f"[ERROR] {type(e).__name__}: {e}")
    
    print(f"\n{'='*70}")
    print("TEST SUMMARY")
    print('='*70)
    print("If all endpoints returned 403/401, we DON'T have access to Source API")
    print("→ Solution: Use SCImago CSV files for quartile data")
    print("\nIf any endpoint returned 200, check output above for quartile fields")
    print('='*70)

if __name__ == "__main__":
    asyncio.run(test_source_api())
