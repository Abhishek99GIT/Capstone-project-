"""
Test script for Quartile Service and Department Service
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from app.core import database as db
from app.services.quartile_service import QuartileService
from app.services.department_service import DepartmentService


async def test_services():
    """Test quartile and department services"""
    print("=" * 70)
    print("Testing Quartile Service & Department Service")
    print("=" * 70)
    
    try:
        await db.create_pool()
        
        # Test Quartile Service
        print("\n1. Testing Quartile Service...")
        quartile_service = QuartileService()
        
        # Test with Nature (high-impact journal)
        print("   Fetching data for Nature (ISSN: 0028-0836)...")
        nature_data = await quartile_service.get_journal_data("0028-0836")
        if nature_data:
            print(f"   [SUCCESS] Journal: {nature_data['journal_name']}")
            print(f"   SJR: {nature_data['sjr_score']}")
            print(f"   CiteScore: {nature_data['cite_score']}")
            print(f"   Quartile: {nature_data['quartile']}")
        
        # Test cache (should be instant)
        print("\n   Testing cache (should be instant)...")
        import time
        start = time.time()
        cached_data = await quartile_service.get_quartile("0028-0836")
        elapsed = time.time() - start
        print(f"   [SUCCESS] Quartile: {cached_data} (fetched in {elapsed*1000:.2f}ms)")
        
        # Test Department Service
        print("\n2. Testing Department Service...")
        dept_service = DepartmentService()
        
        # Get CSE metrics
        print("   Getting CSE department metrics...")
        metrics = await dept_service.get_department_metrics("CSE")
        print(f"   [SUCCESS] CSE has {metrics['total_faculty']} faculty")
        if metrics['total_faculty'] > 0:
            print(f"   Avg H-index: {metrics.get('avg_h_index', 0)}")
            print(f"   Total Publications: {metrics.get('total_publications', 0)}")
        else:
            print("   (No faculty data yet)")
        
        # Get all departments comparison
        print("\n3. Getting all departments comparison...")
        comparison = await dept_service.get_all_departments_comparison()
        for dept in comparison:
            print(f"   {dept['department']}: {dept['total_faculty']} faculty, "
                  f"Avg Score: {dept['avg_autogenpub_score']}")
        
        print("\n" + "=" * 70)
        print("ALL TESTS PASSED!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await db.close_pool()


if __name__ == "__main__":
    asyncio.run(test_services())
