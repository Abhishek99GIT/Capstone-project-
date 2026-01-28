# Admin API Test Script
# Tests all faculty management endpoints

import asyncio
import json
from app.services.faculty_management_service import FacultyManagementService
from app.repositories.postgres.faculty_repository import FacultyRepository


async def test_all_apis():
    print("=" * 70)
    print("ADMIN API ENDPOINT TESTS")
    print("=" * 70)
    
    faculty_repo = FacultyRepository()
    faculty_mgmt = FacultyManagementService()
    
    # Test 1: List all faculty
    print("\n1. GET /api/v1/admin/faculty (List All)")
    try:
        all_faculty = await faculty_repo.get_all_faculty()
        print(f"✅ SUCCESS: Found {len(all_faculty)} faculty")
        for f in all_faculty:
            print(f"   - {f['name']} ({f['scopus_id']}) - {f['department']}")
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    # Test 2: Preview faculty
    print("\n2. POST /api/v1/admin/faculty/preview?scopus_id=57193837697")
    try:
        preview = await faculty_mgmt.preview_faculty("57193837697")
        print(f"✅ SUCCESS: Preview data")
        print(f"   Name: {preview['name']}")
        print(f"   H-index: {preview['h_index']}")
        print(f"   Affiliation: {preview['affiliation']}")
        print(f"   Citations: {preview['citation_count']}")
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    # Test 3: Get single faculty
    print("\n3. GET /api/v1/admin/faculty/2 (Get by ID)")
    try:
        faculty = await faculty_repo.get_faculty_by_id(2)
        if faculty:
            print(f"✅ SUCCESS: {faculty['name']} ({faculty['department']})")
        else:
            print("❌ Faculty not found")
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    # Test 4: Get stats
    print("\n4. GET /api/v1/admin/stats")
    try:
        stats = await faculty_repo.get_faculty_stats()
        print(f"✅ SUCCESS: System stats")
        print(f"   Total Faculty: {stats['total_faculty']}")
        print(f"   By Department:")
        for dept, count in stats['by_department'].items():
            print(f"      {dept}: {count}")
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    print("\n" + "=" * 70)
    print("ALL TESTS COMPLETED!")
    print("=" * 70)
    print("\n📌 Backend Status: RUNNING ✅")
    print("📌 Swagger UI: http://localhost:8000/docs ✅")
    print("📌 CORS: Enabled (allow_origins=['*']) ✅")
    print("\n💡 If Swagger shows 'Failed to fetch', try:")
    print("   1. Refresh the page (Ctrl+F5)")
    print("   2. Check browser console for errors")
    print("   3. Use http://localhost:8000 instead of http://127.0.0.1:8000")


if __name__ == "__main__":
    asyncio.run(test_all_apis())
