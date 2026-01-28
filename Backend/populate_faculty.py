"""
Bulk Faculty Import Script
Uses the quick-add bulk endpoint to populate database with GITAM faculty
"""

import asyncio
import httpx
from typing import List, Dict

# GITAM Faculty Members (sample - you can add more)
FACULTY_DATA = [
    # CSE Department
    {"scopus_id": "57193837697", "department": "CSE", "note": "Dr. Sudeepthi Govathoti"},
    {"scopus_id": "57211495242", "department": "CSE", "note": "Sample CSE Faculty 2"},
    {"scopus_id": "57211495243", "department": "CSE", "note": "Sample CSE Faculty 3"},
    
    # ECE Department
    {"scopus_id": "57211495244", "department": "ECE", "note": "Sample ECE Faculty 1"},
    {"scopus_id": "57211495245", "department": "ECE", "note": "Sample ECE Faculty 2"},
    
    # MECH Department
    {"scopus_id": "57211495246", "department": "MECH", "note": "Sample MECH Faculty 1"},
]


async def preview_faculty(scopus_id: str):
    """Preview faculty data before adding"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"http://localhost:8000/api/v1/admin/faculty/preview",
                params={"scopus_id": scopus_id}
            )
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Found: {data['name']}")
                print(f"      H-index: {data.get('h_index', 'N/A')}")
                print(f"      Citations: {data.get('citation_count', 'N/A')}")
                return True
            else:
                print(f"   ❌ Not found or error: {response.status_code}")
                return False
        except Exception as e:
            print(f"   ❌ Error: {e}")
            return False


async def bulk_add_faculty(faculty_list: List[Dict[str, str]]):
    """Bulk add faculty using quick-add endpoint"""
    
    # Prepare payload
    payload = {
        "faculty": [
            {"scopus_id": f["scopus_id"], "department": f["department"]}
            for f in faculty_list
        ]
    }
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            print("\n🚀 Sending bulk add request...")
            response = await client.post(
                "http://localhost:8000/api/v1/admin/faculty/bulk-quick",
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"\n✅ BULK ADD COMPLETE!")
                print(f"   Total: {data.get('total', 0)}")
                print(f"   Success: {data.get('success', 0)}")
                print(f"   Failed: {data.get('failed', 0)}")
                
                if data.get('errors'):
                    print(f"\n⚠️  Errors encountered:")
                    for error in data['errors'][:5]:  # Show first 5 errors
                        print(f"   - Scopus ID {error.get('scopus_id')}: {error.get('error')}")
                
                return data
            else:
                print(f"❌ Error: {response.status_code}")
                print(f"   {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Exception: {e}")
            return None


async def quick_add_single(scopus_id: str, department: str):
    """Add single faculty using quick-add"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(
                "http://localhost:8000/api/v1/admin/faculty/quick-add",
                json={"scopus_id": scopus_id, "department": department}
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Added: {data.get('name')} ({department})")
                return data
            else:
                print(f"   ❌ Error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"   ❌ Error: {e}")
            return None


async def get_current_stats():
    """Get current faculty statistics"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("http://localhost:8000/api/v1/admin/stats")
            if response.status_code == 200:
                return response.json()
            return None
        except:
            return None


async def main():
    print("=" * 70)
    print("FACULTY DATABASE POPULATION")
    print("=" * 70)
    
    # Step 1: Show current stats
    print("\n📊 Current Database Stats:")
    stats = await get_current_stats()
    if stats:
        print(f"   Total Faculty: {stats.get('total_faculty', 0)}")
        print(f"   By Department:")
        for dept, count in stats.get('by_department', {}).items():
            print(f"      {dept}: {count}")
    
    # Step 2: Preview first faculty
    print(f"\n🔍 Previewing first faculty (Dr. Sudeepthi)...")
    await preview_faculty("57193837697")
    
    # Step 3: Demonstrate single quick-add
    print(f"\n➕ Adding single faculty (if not already added)...")
    await quick_add_single("57193837697", "CSE")
    
    # Step 4: Ask user before bulk import
    print("\n" + "=" * 70)
    print("⚠️  BULK IMPORT READY")
    print("=" * 70)
    print(f"\nReady to import {len(FACULTY_DATA)} faculty members:")
    for f in FACULTY_DATA:
        print(f"   - {f['note']} ({f['scopus_id']}) - {f['department']}")
    
    print("\n⏳ Starting bulk import in 3 seconds...")
    await asyncio.sleep(3)
    
    # Step 5: Bulk import
    result = await bulk_add_faculty(FACULTY_DATA)
    
    # Step 6: Show updated stats
    print("\n📊 Updated Database Stats:")
    stats = await get_current_stats()
    if stats:
        print(f"   Total Faculty: {stats.get('total_faculty', 0)}")
        print(f"   Active Faculty: {stats.get('active_faculty', 0)}")
        print(f"   By Department:")
        for dept, count in stats.get('by_department', {}).items():
            print(f"      {dept}: {count}")
    
    print("\n" + "=" * 70)
    print("✅ DATABASE POPULATION COMPLETE!")
    print("=" * 70)
    print("\n💡 Next Steps:")
    print("   1. View faculty in Swagger: http://localhost:8000/docs")
    print("   2. Test faculty profile API: GET /api/v1/faculty/{scopus_id}")
    print("   3. Test comparison API: POST /api/v1/compare")
    print("   4. Test department stats: GET /api/v1/department/CSE")


if __name__ == "__main__":
    print("\n🎯 NOTE: Update FACULTY_DATA with real GITAM faculty Scopus IDs")
    print("   The sample IDs above are placeholders - replace with actual IDs\n")
    
    asyncio.run(main())
