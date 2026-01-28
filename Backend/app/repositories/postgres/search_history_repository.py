"""
Search History Repository - Track user searches with deduplication
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import json
from app.core import database as db

logger = logging.getLogger(__name__)


class SearchHistoryRepository:
    """Repository for search history tracking"""
    
    async def log_search(
        self,
        search_type: str,
        search_query: Optional[str] = None,
        scopus_id: Optional[str] = None,
        faculty_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[int]:
        """
        Log a search with automatic deduplication
        
        Args:
            search_type: Type of search ('faculty_profile', 'compare', 'batch', 'search_query')
            search_query: The search query text
            scopus_id: Scopus ID if applicable
            faculty_id: Faculty database ID if applicable
            metadata: Extra metadata (JSON)
            
        Returns:
            Search history ID or None if duplicate within 1 hour
        """
        query = """
            INSERT INTO search_history (
                search_type, search_query, scopus_id, faculty_id, metadata
            ) VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT DO NOTHING
            RETURNING id
        """
        
        try:
            # Convert metadata to JSON if provided
            import json
            metadata_json = json.dumps(metadata) if metadata else None
            
            result = await db.fetchone(
                query,
                search_type, search_query, scopus_id, faculty_id, metadata_json
            )
            
            if result:
                logger.info(f"Logged search: {search_type} - {search_query or scopus_id}")
                return result['id']
            else:
                logger.debug(f"Duplicate search within 1 hour: {search_type} - {search_query or scopus_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error logging search: {e}")
            return None
    
    
    async def get_recent_searches(
        self,
        limit: int = 10,
        search_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get recent searches
        
        Args:
            limit: Max number of results
            search_type: Filter by search type
        """
        if search_type:
            query = """
                SELECT * FROM search_history
                WHERE search_type = $1
                ORDER BY searched_at DESC
                LIMIT $2
            """
            results = await db.fetch(query, search_type, limit)
        else:
            query = """
                SELECT * FROM search_history
                ORDER BY searched_at DESC
                LIMIT $1
            """
            results = await db.fetch(query, limit)
        
        parsed_results = []
        
        for r in results:
            item = dict(r)
            if item.get('metadata') and isinstance(item['metadata'], str):
                try:
                    item['metadata'] = json.loads(item['metadata'])
                except:
                    item['metadata'] = {}
            parsed_results.append(item)
            
        return parsed_results
    
    
    async def get_popular_searches(
        self,
        days: int = 7,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get most popular searches in the last N days"""
        query = """
            SELECT 
                search_query,
                scopus_id,
                COUNT(*) as search_count,
                MAX(searched_at) as last_searched
            FROM search_history
            WHERE searched_at >= NOW() - INTERVAL '%s days'
            GROUP BY search_query, scopus_id
            ORDER BY search_count DESC, last_searched DESC
            LIMIT $1
        """
        
        results = await db.fetch(query.replace('%s', str(days)), limit)
        return [dict(r) for r in results]
    
    
    async def clear_history(self, older_than_days: Optional[int] = None):
        """Clear search history"""
        if older_than_days:
            query = """
                DELETE FROM search_history
                WHERE searched_at < NOW() - INTERVAL '%s days'
            """
            await db.execute(query.replace('%s', str(older_than_days)))
            logger.info(f"Cleared search history older than {older_than_days} days")
        else:
            query = "DELETE FROM search_history"
            await db.execute(query)
            logger.info("Cleared all search history")
    
    
    async def get_search_stats(self) -> Dict[str, Any]:
        """Get search statistics"""
        total = await db.fetchval("SELECT COUNT(*) FROM search_history")
        
        by_type = await db.fetch("""
            SELECT search_type, COUNT(*) as count
            FROM search_history
            GROUP BY search_type
            ORDER BY count DESC
        """)
        
        today = await db.fetchval("""
            SELECT COUNT(*) FROM search_history
            WHERE searched_at >= CURRENT_DATE
        """)
        
        return {
            "total_searches": total,
            "searches_today": today,
            "by_type": [dict(r) for r in by_type]
        }
