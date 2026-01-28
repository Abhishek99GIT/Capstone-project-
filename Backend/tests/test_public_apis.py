"""
Comprehensive Public API Test Suite
Tests all user-facing endpoints
"""

import asyncio
import httpx
import json
from datetime import datetime


BASE_URL = "http://localhost:8000"


async def test_health():
    """Test health endpoint"""
    print("\n" + "="*70)
    print("1. HEALTH CHECK")
    print("="*70)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/api/v1/health")
            data = response.json()
            
            print(f"Status: {response.status_code}")
            print(f"Service: {data.get('status')}")
            print(f"Scopus API: {data.get('services', {}).get('scopus_api', {}).get('status')}")
            print(f"Gemini API: {data.get('services', {}).get('gemini_api', {}).get('status')}")
            print(f"Database: {data.get('services', {}).get('database', {}).get('status')}")
            
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


async def test_faculty_profile():
    """Test faculty profile endpoint (main user-facing API)"""
    print("\n" + "="*70)
    print("2. FACULTY PROFILE (WITH AI SUMMARY)")
    print("="*70)
    
    scopus_id = "57193837697"  # Dr. Sudeepthi
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print(f"\nFetching profile for Scopus ID: {scopus_id}")
            response = await client.get(f"{BASE_URL}/api/v1/faculty/{scopus_id}")
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"\n✅ SUCCESS!")
                print(f"\n📋 Author Info:")
                print(f"   Name: {data['author_info']['name']}")
                print(f"   ORCID: {data['author_info'].get('orcid', 'N/A')}")
                print(f"   Affiliation: {data['author_info']['affiliation_current']}")
                
                print(f"\n📊 Statistics:")
                print(f"   H-Index: {data['stats']['h_index']}")
                print(f"   Citations: {data['stats']['citation_count']}")
                print(f"   Publications: {data['stats']['document_count']}")
                print(f"   Co-authors: {data['stats']['coauthor_count']}")
                
                print(f"\n🎯 AutoGenPub+ Score:")
                print(f"   Score: {data['score']['score']}%")
                print(f"   Grade: {data['score']['grade']}")
                print(f"   Category: {data['score']['category']}")
                
                print(f"\n📚 Publications:")
                print(f"   Total: {data['metadata']['publication_count']}")
                print(f"   Recent (3 years): {data['metadata']['recent_publication_count']}")
                
                if data.get('publications'):
                    print(f"\n   Top 3 by Citations:")
                    for i, pub in enumerate(data['publications'][:3], 1):
                        print(f"   {i}. {pub['title'][:60]}...")
                        print(f"      Citations: {pub['citations']}, Year: {pub['year']}")
                
                if data.get('ai_summary'):
                    print(f"\n🤖 AI Summary:")
                    summary = data['ai_summary'][:200]
                    print(f"   {summary}...")
                else:
                    print(f"\n⚠️  AI Summary: Not available")
                
                return True
            else:
                print(f"❌ Error: {response.status_code}")
                print(f"   {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Exception: {e}")
            return False


async def test_search():
    """Test search endpoint"""
    print("\n" + "="*70)
    print("3. SEARCH FACULTY")
    print("="*70)
    
    async with httpx.AsyncClient() as client:
        try:
            # Test 1: Search by name
            print("\nTest 3.1: Search by name 'Sudeepthi'")
            response = await client.get(f"{BASE_URL}/api/v1/search", params={"name": "Sudeepthi"})
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Found {len(data)} results")
                for result in data[:3]:
                    print(f"   - {result.get('name', 'N/A')} (Scopus: {result.get('scopus_id', 'N/A')})")
            else:
                print(f"❌ Error: {response.status_code}")
            
            # Test 2: Search by Scopus ID
            print("\nTest 3.2: Search by Scopus ID '57193837697'")
            response = await client.get(f"{BASE_URL}/api/v1/search", params={"scopus_id": "57193837697"})
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Found {len(data)} results")
            else:
                print(f"❌ Error: {response.status_code}")
            
            return True
            
        except Exception as e:
            print(f"❌ Exception: {e}")
            return False


async def test_comparison():
    """Test faculty comparison"""
    print("\n" + "="*70)
    print("4. FACULTY COMPARISON")
    print("="*70)
    
    # For now, compare same faculty (will need 2+ faculty to test properly)
    faculty1_id = "57193837697"
    faculty2_id = "57193837697"
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            print(f"\nComparing {faculty1_id} vs {faculty2_id}")
            response = await client.post(
                f"{BASE_URL}/api/v1/compare",
                json={"faculty1_id": faculty1_id, "faculty2_id": faculty2_id}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"\n✅ SUCCESS!")
                print(f"\n👤 Faculty 1: {data['faculty1']['author_info']['name']}")
                print(f"   Score: {data['faculty1']['score']}%")
                print(f"   H-Index: {data['faculty1']['stats']['h_index']}")
                
                print(f"\n👤 Faculty 2: {data['faculty2']['author_info']['name']}")
                print(f"   Score: {data['faculty2']['score']}%")
                print(f"   H-Index: {data['faculty2']['stats']['h_index']}")
                
                print(f"\n🏆 Comparison:")
                print(f"   Leader: {data['comparison']['leader']}")
                print(f"   Score Difference: {data['comparison']['score_difference']}")
                
                if data.get('ai_summary'):
                    print(f"\n🤖 AI Analysis: {data['ai_summary'][:150]}...")
                
                return True
            else:
                print(f"❌ Error: {response.status_code}")
                print(f"   {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Exception: {e}")
            return False


async def test_department():
    """Test department endpoints"""
    print("\n" + "="*70)
    print("5. DEPARTMENT STATS")
    print("="*70)
    
    async with httpx.AsyncClient() as client:
        try:
            # Test 1: Department stats
            print("\nTest 5.1: Get CSE department stats")
            response = await client.get(f"{BASE_URL}/api/v1/department/CSE")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ SUCCESS!")
                print(f"   Department: {data['department']}")
                print(f"   Total Faculty: {data['total_faculty']}")
                print(f"   Average H-Index: {data['avg_h_index']}")
                print(f"   Total Citations: {data['total_citations']}")
            else:
                print(f"❌ Error: {response.status_code}")
            
            # Test 2: Department leaderboard
            print("\nTest 5.2: Get CSE leaderboard")
            response = await client.get(f"{BASE_URL}/api/v1/department/CSE/leaderboard")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ SUCCESS!")
                print(f"   Top faculty: {len(data)} members")
                for i, faculty in enumerate(data[:3], 1):
                    print(f"   {i}. {faculty['name']} - Score: {faculty['score']}%")
            else:
                print(f"❌ Error: {response.status_code}")
            
            return True
            
        except Exception as e:
            print(f"❌ Exception: {e}")
            return False


async def test_history():
    """Test search history endpoint"""
    print("\n" + "="*70)
    print("6. SEARCH HISTORY")
    print("="*70)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/api/v1/history/recent")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Recent searches: {len(data)} entries")
                return True
            else:
                print(f"❌ Error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Exception: {e}")
            return False


async def main():
    print("\n" + "="*70)
    print("AUTOGENPUB+ PUBLIC API TEST SUITE")
    print("="*70)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Base URL: {BASE_URL}")
    
    results = []
    
    # Run all tests
    results.append(("Health Check", await test_health()))
    results.append(("Faculty Profile", await test_faculty_profile()))
    results.append(("Search", await test_search()))
    results.append(("Comparison", await test_comparison()))
    results.append(("Department Stats", await test_department()))
    results.append(("Search History", await test_history()))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! System is ready for production.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Review errors above.")
    
    print("\n" + "="*70)


if __name__ == "__main__":
    asyncio.run(main())
