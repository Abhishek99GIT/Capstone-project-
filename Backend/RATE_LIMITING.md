# API Rate Limiting Implementation

## Overview

This document explains the API rate limiting implementation to ensure sequential external API calls to Scopus and Gemini.

## Problem

Without rate limiting, multiple concurrent requests to external APIs (Scopus and Gemini) can cause:
- **Quota exhaustion**: Hitting API limits faster
- **429 Rate Limit errors**: API rejecting concurrent requests  
- **Unreliable behavior**: Race conditions and request failures
- **Difficult debugging**: Hard to track which request caused issues

## Solution

**Semaphore-based Rate Limiter** - Only one API call at a time per external service.

### Implementation

**File**: `app/core/rate_limiter.py`

```python
import asyncio
from contextlib import asynccontextmanager

class APIRateLimiter:
    """Singleton rate limiter using asyncio.Semaphore"""
    
    def __init__(self):
        # Semaphore(1) = max 1 concurrent call
        self._scopus_semaphore = asyncio.Semaphore(1)
        self._gemini_semaphore = asyncio.Semaphore(1)
    
    @asynccontextmanager
    async def scopus_call(self):
        """Sequential Scopus API access"""
        async with self._scopus_semaphore:
            yield
    
    @asynccontextmanager
    async def gemini_call(self):
        """Sequential Gemini API access"""
        async with self._gemini_semaphore:
            yield
```

### Usage

All external API calls are wrapped with the rate limiter:

```python
# Scopus API call
async with rate_limiter.scopus_call():
    response = await client.get(scopus_url, headers=headers)

# Gemini API call
async with rate_limiter.gemini_call():
    response = await client.models.generate_content(...)
```

## Files Modified

### Scopus Repositories
1. **`author_repository.py`**
   - `get_author_by_id()` - Author retrieval
   - `search_author_by_name()` - Author search
   - `search_authors_raw()` - Raw search

2. **`search_repository.py`**
   - `search_publications()` - Publication search

3. **`abstract_repository.py`**
   - `get_abstract()` - Abstract retrieval

### Gemini Repository
4. **`gemini_repository.py`**
   - `generate_faculty_summary()` - AI summary generation
   - `generate_comparison_summary()` - Comparison generation

## Behavior

### Before Rate Limiting
```
Request 1 (Author A) ──────►  Scopus API ◄────── Request 2 (Author B)
Request 3 (Author C) ──────►  Scopus API ◄────── Request 4 (Author D)
❌ 4 concurrent requests = potential quota issues
```

### After Rate Limiting
```
Request 1 ──► [LOCK] ──► Scopus API ──► [UNLOCK]
Request 2 ──────────────► [LOCK] ──► Scopus API ──► [UNLOCK]  
Request 3 ──────────────────────────► [LOCK] ──► Scopus API
✅ Sequential execution = reliable & quota-safe
```

## Benefits

✅ **No concurrent API calls** - One at a time per service
✅ **Quota protection** - Controlled API usage
✅ **Reliable** - No rate limit errors from concurrency
✅ **Easy debugging** - Clear request ordering
✅ **Automatic** - No code changes needed in services

## Testing

Quick-add faculty tests confirm rate limiting works:

```
✅ Preview (57193837697) - Sequential Scopus call
✅ Quick Add - Sequential Scopus call  
✅ Bulk Add (2 entries) - Sequential calls (Request 2 waits for Request 1)
```

All tests passing with correct data extraction!

## Production Impact

- **Latency**: Slight increase for concurrent requests (they queue)
- **Reliability**: Significantly improved
- **Quota usage**: More predictable and controlled
- **Error rate**: Reduced 429 errors

**Recommended for production use** ✅
