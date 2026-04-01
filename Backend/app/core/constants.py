"""
Application constants
"""

# Scopus API Views
class ScopusViews:
    """View options for Scopus APIs"""
    LIGHT = "LIGHT"
    STANDARD = "STANDARD"
    ENHANCED = "ENHANCED"
    COMPLETE = "COMPLETE"
    METRICS = "METRICS"
    FULL = "FULL"  # For Abstract API
    REF = "REF"  # For Abstract API with references


# API Endpoints
class ScopusEndpoints:
    """Scopus API base URLs"""
    AUTHOR_BASE = "https://api.elsevier.com/content/author"
    SEARCH = "https://api.elsevier.com/content/search/scopus"
    ABSTRACT_BASE = "https://api.elsevier.com/content/abstract"
    AFFILIATION_BASE = "https://api.elsevier.com/content/affiliation"


# Cache Keys
class CacheKeys:
    """Cache key prefixes"""
    AUTHOR = "scopus_author"
    SEARCH = "scopus_search"
    ABSTRACT = "scopus_abstract"
    AFFILIATION = "scopus_affiliation"
    GITAM = "gitam_profile"
    GEMINI = "gemini_summary"


# Limits
class Limits:
    """API and processing limits"""
    SCOPUS_MAX_SEARCH_RESULTS = 5000
    SCOPUS_SEARCH_PAGE_SIZE = 25  # For COMPLETE view
    SCOPUS_SEARCH_PAGE_SIZE_STANDARD = 200  # For STANDARD view
    
    GEMINI_MAX_INPUT_TOKENS = 950_000  # 95% of 1M
    GEMINI_MAX_OUTPUT_TOKENS = 8_192
    
    MAX_PUBLICATIONS_FOR_ABSTRACT = 10  # Fetch abstracts for top N
    MAX_PUBLICATIONS_FOR_GEMINI = 50  # Send to Gemini


# Department Configuration
VALID_DEPARTMENTS = ['CSE', 'ECE', 'MECH']

# Scopus Affiliation IDs for known institutions
# Find more at: https://www.scopus.com/affil/profile.uri?afid=<ID>
GITAM_AF_ID = "60071779"  # Gandhi Institute of Technology and Management (GITAM)
