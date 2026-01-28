"""
Test script to verify PostgreSQL connection and repositories
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.core import database as db
from app.repositories.postgres.faculty_repository import FacultyRepository
from app.repositories.postgres.search_history_repository import SearchHistoryRepository


async def test_connection():
    """Test database connection"""
    print("=" * 70)
    print("Testing PostgreSQL Connection")
    print("=" * 70)
    
    try:
        # Create connection pool
        await db.create_pool()
        print("[SUCCESS] Connection pool created\n")
        
        # Test raw query
        result = await db.fetchval("SELECT COUNT(*) FROM faculty")
        print(f"Faculty count: {result}")
        
        # Test faculty repository
        print("\nTesting Faculty Repository...")
        faculty_repo = FacultyRepository()
        
        # Add a test faculty
        test_faculty = await faculty_repo.add_faculty(
            scopus_id="12345678900",
            name="Dr. Test Faculty",
            department="CSE",
            given_name="Test",
            surname="Faculty",
            email="test@gitam.edu",
            designation="Assistant Professor"
        )
        print(f"[SUCCESS] Added faculty: {test_faculty['name']}")
        
        # Retrieve faculty
        retrieved = await faculty_repo.get_faculty_by_scopus_id("12345678900")
        print(f"[SUCCESS] Retrieved faculty: {retrieved['name']}")
        
        # Get all CSE faculty
        cse_faculty = await faculty_repo.get_all_faculty(department="CSE")
        print(f"[SUCCESS] Found {len(cse_faculty)} CSE faculty")
        
        # Test search history repository
        print("\nTesting Search History Repository...")
        history_repo = SearchHistoryRepository()
        
        # Log a search
        search_id = await history_repo.log_search(
            search_type="faculty_profile",
            search_query="Test Faculty",
            scopus_id="12345678900"
        )
        print(f"[SUCCESS] Logged search: ID {search_id}")
        
        # Try duplicate search (should be deduplicated)
        duplicate_id = await history_repo.log_search(
            search_type="faculty_profile",
            search_query="Test Faculty",
            scopus_id="12345678900"
        )
        if duplicate_id is None:
            print("[SUCCESS] Duplicate search correctly deduplicated")
        
        # Get recent searches
        recent = await history_repo.get_recent_searches(limit=5)
        print(f"[SUCCESS] Found {len(recent)} recent searches")
        
        # Get stats
        stats = await history_repo.get_search_stats()
        print(f"[SUCCESS] Search stats: {stats['total_searches']} total")
        
        # Clean up test data
        print("\nCleaning up test data...")
        await faculty_repo.delete_faculty("12345678900", soft_delete=False)
        print("[SUCCESS] Test faculty deleted")
        
        print("\n" + "=" * 70)
        print("ALL TESTS PASSED!")
        print("=" * 70)
        print("\nDatabase is ready for use!")
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close pool
        await db.close_pool()
        print("\nConnection pool closed")


if __name__ == "__main__":
    asyncio.run(test_connection())
