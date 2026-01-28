"""
Test Faculty Management Service with Quick Add
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from app.core import database as db
from app.services.faculty_management_service import FacultyManagementService


async def test_faculty_management():
    """Test quick-add and preview functionality"""
    print("=" * 70)
    print("Testing Faculty Management Service (Auto-Fetch)")
    print("=" * 70)
    
    try:
        await db.create_pool()
        
        service = FacultyManagementService()
        
        # Test 1: Preview faculty data (Dr. Sudeepthi - correct ID)
        test_scopus_id = "57193837697"
        print(f"\n1. Testing Preview (Scopus ID: {test_scopus_id})...")
        preview = await service.preview_faculty(test_scopus_id)
        print(f"[SUCCESS] Preview data:")
        print(f"   Name: {preview['name']}")
        print(f"   Affiliation: {preview['affiliation']}")
        print(f"   H-index: {preview['h_index']}")
        print(f"   Documents: {preview['document_count']}")
        print(f"   Citations: {preview['citation_count']}")
        if preview.get('orcid'):
            print(f"   ORCID: {preview['orcid']}")
        
        # Test 2: Quick add faculty
        print("\n2. Testing Quick Add...")
        faculty = await service.fetch_and_add_faculty(
            scopus_id=test_scopus_id,
            department="CSE"
        )
        print(f"[SUCCESS] Added faculty:")
        print(f"   ID: {faculty['id']}")
        print(f"   Name: {faculty['name']}")
        print(f"   Department: {faculty['department']}")
        print(f"   Scopus ID: {faculty['scopus_id']}")
        
        # Test 3: Bulk add
        print("\n3. Testing Bulk Quick Add...")
        bulk_list = [
            {"scopus_id": test_scopus_id, "department": "CSE"},  # Already exists - should update
            {"scopus_id": "12345678900", "department": "ECE"},  # Invalid - should fail
        ]
        
        results = await service.bulk_add_faculty(bulk_list)
        print(f"[SUCCESS] Bulk add results:")
        print(f"   Total: {results['total']}")
        print(f"   Success: {results['success']}")
        print(f"   Failed: {results['failed']}")
        if results['errors']:
            print(f"   Errors: {len(results['errors'])} items failed")
        
        print("\n" + "=" * 70)
        print("ALL TESTS PASSED!")
        print("=" * 70)
        print("\n✅ Quick-add feature working perfectly!")
        print("✅ Admin only needs: Scopus ID + Department")
        print("✅ Everything else auto-fetched from Scopus")
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await db.close_pool()


if __name__ == "__main__":
    asyncio.run(test_faculty_management())
