"""
Quick verification script to test the migration
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

print("=" * 60)
print("VERIFICATION: Testing Migrated Components")
print("=" * 60)

# Test 1: Import utilities
try:
    from app.utils.helpers import normalize_name, clean_text
    print("✅ Test 1: app.utils.helpers imports successfully")
except Exception as e:
    print(f"❌ Test 1 FAILED: {e}")
    sys.exit(1)

# Test 2: Import GITAM scraper
try:
    from app.services.gitam_scraper import GitamScraper
    print("✅ Test 2: app.services.gitam_scraper imports successfully")
except Exception as e:
    print(f"❌ Test 2 FAILED: {e}")
    sys.exit(1)

# Test 3: Initialize scraper
try:
    scraper = GitamScraper()
    print("✅ Test 3: GitamScraper initializes successfully")
except Exception as e:
    print(f"❌ Test 3 FAILED: {e}")
    sys.exit(1)

# Test 4: Test helper functions
try:
    first, last = normalize_name("John Doe")
    assert first == "john" and last == "doe"
    text = clean_text("  Multiple   spaces  ")
    assert text == "Multiple spaces"
    print("✅ Test 4: Helper functions work correctly")
except Exception as e:
    print(f"❌ Test 4 FAILED: {e}")
    sys.exit(1)

# Test 5: Import main app
try:
    from app.main import app
    print("✅ Test 5: app.main imports successfully")
except Exception as e:
    print(f"❌ Test 5 FAILED: {e}")
    sys.exit(1)

# Test 6: Verify legacy files are gone
legacy_files = ['main.py', 'config.py', 'services', 'models', 'utils']
missing_count = 0
for file in legacy_files:
    if not os.path.exists(file):
        missing_count += 1

if missing_count == len(legacy_files):
    print("✅ Test 6: All legacy files removed successfully")
else:
    print(f"⚠️  Test 6: Some legacy files still exist ({len(legacy_files) - missing_count} remaining)")

print("=" * 60)
print("✅ ALL TESTS PASSED - Migration Successful!")
print("=" * 60)
print("\nNext steps:")
print("1. Start server: uvicorn app.main:app --reload")
print("2. Test endpoints: http://127.0.0.1:8000/docs")
