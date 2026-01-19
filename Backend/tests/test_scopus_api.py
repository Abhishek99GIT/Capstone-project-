"""
Test script for Scopus API connectivity and functionality.
Tests all 4 Scopus APIs: Author Retrieval, Search, Abstract, Affiliation

Run: python -m tests.test_scopus_api
"""

import os
import asyncio
import httpx
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

SCOPUS_API_KEY = os.getenv("SCOPUS_API_KEY")
SCOPUS_INST_TOKEN = os.getenv("SCOPUS_INST_TOKEN")

if not SCOPUS_API_KEY:
    raise ValueError("SCOPUS_API_KEY not found in .env file")

# Test configuration
TEST_AUTHOR_ID = "57193837697"  # Example Scopus Author ID
TEST_SCOPUS_DOC_ID = "85123456789"  # Will be replaced with actual from search
TEST_AFFILIATION_ID = "60025038"  # GITAM University
TEST_AUTHOR_NAME = "Sudeepthi Govathoti"


class ScopusAPITester:
    def __init__(self):
        self.headers = {
            "X-ELS-APIKey": SCOPUS_API_KEY,
            "Accept": "application/json"
        }
        
        # Add institutional token if available
        if SCOPUS_INST_TOKEN:
            self.headers["X-ELS-Insttoken"] = SCOPUS_INST_TOKEN
            print("✅ Using institutional token for full access")
        else:
            print("⚠️  No institutional token found - limited access")
        
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        await self.client.aclose()
    
    def print_section(self, title):
        print("\n" + "="*70)
        print(f"  {title}")
        print("="*70)
    
    def print_result(self, test_name, success, details=""):
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    → {details}")
    
    async def test_author_retrieval(self):
        """Test Author Retrieval API"""
        self.print_section("1. Author Retrieval API")
        
        url = f"https://api.elsevier.com/content/author/author_id/{TEST_AUTHOR_ID}?view=ENHANCED"
        
        try:
            response = await self.client.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                author_response = data.get("author-retrieval-response", [{}])[0]
                
                # Extract key information
                coredata = author_response.get("coredata", {})
                profile = author_response.get("author-profile", {})
                preferred_name = profile.get("preferred-name", {})
                
                name = f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip()
                h_index = profile.get("h-index", {}).get("$", "N/A")
                citations = coredata.get("citation-count", "N/A")
                doc_count = coredata.get("document-count", "N/A")
                
                self.print_result(
                    "Author Retrieval",
                    True,
                    f"Found: {name}, H-Index: {h_index}, Citations: {citations}, Docs: {doc_count}"
                )
                
                # Check for institutional token benefit
                affils = profile.get("affiliation-history", {}).get("affiliation", [])
                if affils:
                    self.print_result("Affiliation History", True, f"Found {len(affils) if isinstance(affils, list) else 1} affiliations")
                
                return True
            
            else:
                self.print_result("Author Retrieval", False, f"HTTP {response.status_code}: {response.text[:200]}")
                return False
        
        except Exception as e:
            self.print_result("Author Retrieval", False, f"Error: {str(e)}")
            return False
    
    async def test_search_api(self):
        """Test Scopus Search API"""
        self.print_section("2. Scopus Search API")
        
        # Test 1: Search by author ID
        url = f"https://api.elsevier.com/content/search/scopus?query=AU-ID({TEST_AUTHOR_ID})&count=5&view=COMPLETE"
        
        try:
            response = await self.client.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("search-results", {})
                total = results.get("opensearch:totalResults", "0")
                entries = results.get("entry", [])
                
                self.print_result(
                    "Search by Author ID",
                    True,
                    f"Found {total} total publications, retrieved {len(entries)}"
                )
                
                if entries:
                    first_pub = entries[0]
                    title = first_pub.get("dc:title", "N/A")
                    year = first_pub.get("prism:coverDate", "N/A")[:4]
                    citations = first_pub.get("citedby-count", "0")
                    
                    self.print_result(
                        "Publication Details",
                        True,
                        f"Latest: '{title[:50]}...' ({year}), Citations: {citations}"
                    )
                    
                    # Save a valid Scopus ID for abstract test
                    global TEST_SCOPUS_DOC_ID
                    eid = first_pub.get("eid", "")
                    if eid and "2-s2.0-" in eid:
                        TEST_SCOPUS_DOC_ID = eid.split("2-s2.0-")[-1]
                        self.print_result("Extracted Scopus ID", True, f"ID: {TEST_SCOPUS_DOC_ID}")
                
                return True
            
            else:
                self.print_result("Search by Author ID", False, f"HTTP {response.status_code}: {response.text[:200]}")
                return False
        
        except Exception as e:
            self.print_result("Search API", False, f"Error: {str(e)}")
            return False
    
    async def test_abstract_retrieval(self):
        """Test Abstract Retrieval API"""
        self.print_section("3. Abstract Retrieval API")
        
        url = f"https://api.elsevier.com/content/abstract/scopus_id/{TEST_SCOPUS_DOC_ID}?view=FULL"
        
        try:
            response = await self.client.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                abstract_response = data.get("abstracts-retrieval-response", {})
                coredata = abstract_response.get("coredata", {})
                
                title = coredata.get("dc:title", "N/A")
                abstract = coredata.get("dc:description", "N/A")
                
                self.print_result(
                    "Abstract Retrieval",
                    True,
                    f"Title: '{title[:50]}...'"
                )
                
                if abstract and abstract != "N/A":
                    abstract_preview = abstract[:100] + "..." if len(abstract) > 100 else abstract
                    self.print_result("Abstract Text", True, f"'{abstract_preview}'")
                else:
                    self.print_result("Abstract Text", False, "No abstract available")
                
                return True
            
            else:
                self.print_result("Abstract Retrieval", False, f"HTTP {response.status_code}: {response.text[:200]}")
                return False
        
        except Exception as e:
            self.print_result("Abstract Retrieval", False, f"Error: {str(e)}")
            return False
    
    async def test_affiliation_retrieval(self):
        """Test Affiliation Retrieval API"""
        self.print_section("4. Affiliation Retrieval API")
        
        url = f"https://api.elsevier.com/content/affiliation/affiliation_id/{TEST_AFFILIATION_ID}"
        
        try:
            response = await self.client.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                affil_response = data.get("affiliation-retrieval-response", {})
                coredata = affil_response.get("coredata", {})
                
                name = coredata.get("affiliation-name", "N/A")
                city = coredata.get("city", "N/A")
                country = coredata.get("country", "N/A")
                doc_count = coredata.get("document-count", "N/A")
                author_count = coredata.get("author-count", "N/A")
                
                self.print_result(
                    "Affiliation Retrieval",
                    True,
                    f"{name} ({city}, {country})"
                )
                self.print_result(
                    "Affiliation Stats",
                    True,
                    f"Documents: {doc_count}, Authors: {author_count}"
                )
                
                return True
            
            else:
                self.print_result("Affiliation Retrieval", False, f"HTTP {response.status_code}: {response.text[:200]}")
                return False
        
        except Exception as e:
            self.print_result("Affiliation Retrieval", False, f"Error: {str(e)}")
            return False
    
    async def test_rate_limits(self):
        """Check rate limit headers"""
        self.print_section("5. Rate Limit Monitoring")
        
        url = f"https://api.elsevier.com/content/author/author_id/{TEST_AUTHOR_ID}"
        
        try:
            response = await self.client.get(url, headers=self.headers)
            
            # Check rate limit headers
            rate_limit = response.headers.get("X-RateLimit-Limit", "N/A")
            rate_remaining = response.headers.get("X-RateLimit-Remaining", "N/A")
            rate_reset = response.headers.get("X-RateLimit-Reset", "N/A")
            
            self.print_result(
                "Rate Limit Info",
                True,
                f"Limit: {rate_limit}, Remaining: {rate_remaining}, Reset: {rate_reset}"
            )
            
            if rate_remaining != "N/A":
                try:
                    remaining_int = int(rate_remaining)
                    if remaining_int < 100:
                        print(f"    ⚠️  WARNING: Only {remaining_int} requests remaining!")
                except:
                    pass
            
            return True
        
        except Exception as e:
            self.print_result("Rate Limit Check", False, f"Error: {str(e)}")
            return False


async def main():
    print("\n🔬 Scopus API Connectivity Test")
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔑 API Key: {SCOPUS_API_KEY[:10]}...{SCOPUS_API_KEY[-5:]}")
    
    tester = ScopusAPITester()
    
    try:
        results = []
        
        # Run all tests
        results.append(await tester.test_author_retrieval())
        results.append(await tester.test_search_api())
        results.append(await tester.test_abstract_retrieval())
        results.append(await tester.test_affiliation_retrieval())
        results.append(await tester.test_rate_limits())
        
        # Summary
        print("\n" + "="*70)
        print("  TEST SUMMARY")
        print("="*70)
        
        passed = sum(results)
        total = len(results)
        percentage = (passed / total) * 100
        
        print(f"✅ Passed: {passed}/{total} ({percentage:.0f}%)")
        
        if passed == total:
            print("🎉 All Scopus APIs are working correctly!")
        else:
            print("⚠️  Some tests failed. Check the details above.")
        
    finally:
        await tester.close()


if __name__ == "__main__":
    asyncio.run(main())
